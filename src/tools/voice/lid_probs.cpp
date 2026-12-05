// lid_probs: a resident Whisper spoken-language-ID process on whisper.cpp (any ggml backend; Vulkan on the iGPU here).
//
// Why: whisper-cli only prints the top language, and whisper-server computes the language probabilities in an extra
// encoder pass. This program keeps the model loaded and answers each request with ONE encoder pass: the log-Mel of
// the audio (padded with 30 s of silence, as whisper.cpp always does), whisper_lang_auto_detect, and every language
// probability. Audio arrives on stdin and stays in RAM; nothing is written to disk.
//
// Protocol (binary in, JSON lines out):
//   stdin : repeated [uint32 little-endian sample count n][n float32 samples, 16 kHz mono]
//   stdout: first {"ready": true, "load_ms": ...}, then one line per request:
//           {"samples", "mel_ms", "lid_ms", "top", "p", "probs": [[lang, p] x 30, sorted]}
// Run:   GGML_VK_VISIBLE_DEVICES=0 lid_probs ~/models/hemy-voice/whisper.cpp/ggml-large-v3-turbo.bin 4
// Build: g++ -O2 -std=c++17 -I<whisper.cpp>/include -I<whisper.cpp>/ggml/include lid_probs.cpp \
//            -L<build>/bin -lwhisper -lggml -lggml-base -Wl,-rpath,<build>/bin -o <build>/bin/lid_probs
// Used by src/tools/voice/bench_whispercpp.py --mode pipe (docs/voice/bench.md). MIT-licensed whisper.cpp v1.9.6 API.
#include "whisper.h"

#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>

static double ms_since(std::chrono::steady_clock::time_point t) {
    return std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t).count();
}

int main(int argc, char ** argv) {
    if (argc < 2) {
        fprintf(stderr, "usage: %s MODEL [THREADS]\n", argv[0]);
        return 2;
    }
    const int n_threads = argc > 2 ? atoi(argv[2]) : 4;
    whisper_context_params cp = whisper_context_default_params();
    cp.use_gpu = true;
    const auto t_load = std::chrono::steady_clock::now();
    whisper_context * ctx = whisper_init_from_file_with_params(argv[1], cp);
    if (ctx == nullptr) {
        fprintf(stderr, "lid_probs: failed to load %s\n", argv[1]);
        return 1;
    }
    printf("{\"ready\": true, \"load_ms\": %.1f}\n", ms_since(t_load));
    fflush(stdout);

    const int n_lang = whisper_lang_max_id() + 1;
    std::vector<float> probs(n_lang);
    std::vector<int> order(n_lang);
    std::vector<float> pcm;
    for (;;) {
        uint32_t n = 0;
        if (fread(&n, sizeof n, 1, stdin) != 1) {
            break;  // EOF: the caller closed the pipe
        }
        if (n > 16000u * 120u) {
            fprintf(stderr, "lid_probs: request too long (%u samples)\n", n);
            return 3;
        }
        pcm.resize(n);
        if (n > 0 && fread(pcm.data(), sizeof(float), n, stdin) != n) {
            break;
        }
        const auto t0 = std::chrono::steady_clock::now();
        if (whisper_pcm_to_mel(ctx, pcm.data(), (int) n, n_threads) != 0) {
            printf("{\"error\": \"mel\"}\n");
            fflush(stdout);
            continue;
        }
        const double mel_ms = ms_since(t0);
        const auto t1 = std::chrono::steady_clock::now();
        const int id = whisper_lang_auto_detect(ctx, 0, n_threads, probs.data());
        const double lid_ms = ms_since(t1);
        if (id < 0) {
            printf("{\"error\": \"lid\", \"code\": %d}\n", id);
            fflush(stdout);
            continue;
        }
        for (int i = 0; i < n_lang; i++) {
            order[i] = i;
        }
        std::sort(order.begin(), order.end(), [&](int a, int b) { return probs[a] > probs[b]; });
        printf("{\"samples\": %u, \"mel_ms\": %.1f, \"lid_ms\": %.1f, \"top\": \"%s\", \"p\": %.6f, \"probs\": [",
               n, mel_ms, lid_ms, whisper_lang_str(id), probs[id]);
        for (int k = 0; k < 30 && k < n_lang; k++) {
            printf("%s[\"%s\", %.6f]", k ? ", " : "", whisper_lang_str(order[k]), probs[order[k]]);
        }
        printf("]}\n");
        fflush(stdout);
    }
    whisper_free(ctx);
    return 0;
}
