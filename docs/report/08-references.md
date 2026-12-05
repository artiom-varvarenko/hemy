<!-- Full reference list behind "## References" of technical_report.md (same numbers). Written by the repro-refs writer on
     Fri 4 Dec 2026, 18:15-18:35 CET; brought up to date by the report fixer on 4 Dec at about 21:00 CET: which numbers the
     report cites, [36], [42], [60], [77], and the files copied to docs/report/sources/.
     Numbers are stable: add new sources at the end of their group, or after [82], so that the numbering does not shift.
     [71]-[82] come from pitch/FACTS.md as it was at 18:15 on 4 Dec. -->

## References". Writer: repro-refs (hemy-report-v1), Fri 4 Dec 2026, written 18:15-18:35 CET.
     Numbers are stable: 07-models.md cites [1]-[10], [21], [80] and [81]. Add new sources at the end of their group, or after [70], so
     the numbering does not shift.
     pitch/FACTS.md appeared at about 18:15 and its web sources were added as [71]-[82] (read at 18:17-18:22; FACTS.md may
     change after that). Report sections 01-03 and 05 did not exist yet: when they appear, add any source they cite that is
     missing here. 04-data.md's source list is covered by [1], [18], [43], [44], [46], [48], [50], [52]-[54],
     [56], [59], [61] and [65]. -->

## References

**Cited in the technical report:** [1], [2], [4]–[8], [18], [21], [30], [33], [35], [36], [42]–[46], [48], [49], [52]–[54], [56] and [59]. The other entries are sources of the team's research, of `docs/report/07-models.md` and of the pitch fact sheet; they are kept so that the numbers stay stable.

**How the sources were checked.**
- *Link OK* means the URL returned HTTP 200 when this writer checked it on 4 Dec 2026 between 17:59 and 18:22 CET.
- *Blocks scripts* means the site refused or challenged automated requests (HTTP 403 or 202), so the link was not checked that way.
- *Checked in* names the project's fact-check file in which the cited passage was read at the source during the event.
- *Not opened* means the citation is bibliographic only: [43], [44] and [45] are named as the origin of a standard method (the sequential test, the bound for a guesser, the Wilson interval), and no number is taken from them.

### Apertus, model files and software

1. Project Apertus et al. (2026). *Apertus 1.5: From Open Text Models to Open Multimodal Reasoners.* arXiv:2610.15542. https://arxiv.org/abs/2610.15542. Cited: §2.1.1 and Table 34 (image tokenizer, image evaluations); §5.6 and Table 35 (word error rates). Checked in findings/face-chat.verify.md; link OK.
2. Swiss AI Initiative. *Apertus-v1.5-8B* (model card). https://huggingface.co/swiss-ai/Apertus-v1.5-8B. Link OK.
3. Swiss AI Initiative. *Apertus-v1.5-70B* (model card). https://huggingface.co/swiss-ai/Apertus-v1.5-70B. Link OK.
4. A. Martin. *apertus-v1.5-8b-text*: text-only bf16 conversion of [2], Apache-2.0. https://huggingface.co/andreasmartin/apertus-v1.5-8b-text. Link OK.
5. Colby. *apertus-v1.5-8b-text-Q4_K_M-GGUF*, revision 248ec68a63e219e3f061e4c946fc8a20d63b9975. https://huggingface.co/Colby/apertus-v1.5-8b-text-Q4_K_M-GGUF. Link OK.
6. m1rkocasu. *Apertus-v1.5-8B-text-MLX-4bit-DWQ*, revision 596be525b99190e7237a275586e5b17de48c3e84. https://huggingface.co/m1rkocasu/Apertus-v1.5-8B-text-MLX-4bit-DWQ. Link OK.
7. ggml-org. *llama.cpp*, release b12977 (commit 1579b02, 4 Dec 2026). https://github.com/ggml-org/llama.cpp/releases/tag/b12977. Link OK.
8. ml-explore (Apple). *mlx-lm* (version 0.32.2 used). https://github.com/ml-explore/mlx-lm. Link OK.
9. Speech-to-text software:
   - OpenAI. *whisper-large-v3-turbo* (MIT). https://huggingface.co/openai/whisper-large-v3-turbo.
   - CTranslate2 conversion, revision 0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf. https://huggingface.co/dropbox-dash/faster-whisper-large-v3-turbo.
   - *faster-whisper* 1.2.1. https://github.com/SYSTRAN/faster-whisper.

   All three links OK.
10. Silero Team. *Silero VAD*, v6.3 (commit 63d4a2a7). https://github.com/snakers4/silero-vad. Link OK.
11. G. Gerganov et al. *whisper.cpp*. https://github.com/ggml-org/whisper.cpp. Link OK.
12. A. Barbaresi. *py3langid* 0.4.0, a fork of langid.py. https://github.com/adbar/py3langid. Link OK.
13. Rhasspy. *piper-voices*: planned text-to-speech voices. https://huggingface.co/rhasspy/piper-voices. Link OK.
14. CIS LMU. *GlotLID*: a candidate for language identification. https://github.com/cisnlp/GlotLID. Link OK.
15. SpeechBrain. *spkrec-ecapa-voxceleb* (research probe). https://huggingface.co/speechbrain/spkrec-ecapa-voxceleb. Link OK.
16. L. Wang et al. *multilingual-e5-small* (research probe). https://huggingface.co/intfloat/multilingual-e5-small. Link OK.
17. Qwen Team. *Qwen3.5-4B*, and the MLX 4-bit conversion used in the research probe:
    - https://huggingface.co/Qwen/Qwen3.5-4B
    - https://huggingface.co/mlx-community/Qwen3.5-4B-4bit

    Both links OK.

### Event

18. Hack Apertus. *Terms and Conditions*, version of 28 Aug 2026. https://hackapertus.ch/terms-and-conditions. Blocks scripts.
19. Hack Apertus. *Basel challenges: model requirements*. https://hackapertus.notion.site/basel-challenges-model-requirements. Link OK.
20. Hack Apertus. *Basel resources and tools*. https://hackapertus.notion.site/basel-resources-tools. Link OK.
21. Keera. *Gateway documentation* (event access to Apertus at CSCS). https://docs.keera.ch. Link OK.
22. Hack Apertus. *basel-helbling*: the challenge template repository. https://github.com/HackApertus/basel-helbling. Link OK.
23. sprintd. *Hack Apertus Basel* event page. https://app.sprintd.org/events/hack-apertus-basel. Link OK.
24. Hack Apertus. *FAQ*. https://hackapertus.ch/faq. Blocks scripts.

### The robot and Helbling

25. temi. *temi SDK* (version 1.139.0, Apache-2.0). https://github.com/robotemi/sdk. Checked in findings/temi.verify.md; link OK.
26. temi. *LocalFace* (SDK wiki page). https://raw.githubusercontent.com/wiki/robotemi/sdk/LocalFace.md. Link OK.
27. temi. *Specs* page, archived 16 Jun 2021 (temi V2). http://web.archive.org/web/20210616104117/https://www.robotemi.com/specs/. Checked in findings/temi.verify.md; link OK.
28. temi. *FAQ*. https://www.robotemi.com/faq. Checked in findings/temi.verify.md; link OK.
29. Helbling. *START Hack 2025: Taking the Helbling Voice Assistant to the next level*. https://helbling.ch/en/news/news/start-hack-2025-taking-the-helbling-voice-assistant-to-the-next-level. Checked in findings/prior-art.verify.md; link OK.

### Identity assurance and knowledge-based authentication

30. NIST. *SP 800-63A-4, Digital Identity Guidelines: Identity Proofing and Enrollment* (2025). https://pages.nist.gov/800-63-4/sp800-63a.html. Checked in findings/prior-art.verify.md and privacy-law.verify.md; link OK.
31. NIST. *SP 800-63B-4, Digital Identity Guidelines: Authentication and Authenticator Management* (2025). https://pages.nist.gov/800-63-4/sp800-63b.html. Checked in findings/attack-model.verify.md; link OK.
32. NIST. *SP 800-63A and SP 800-63B, Revision 3* (2017; superseded by [30], [31]). Both links OK:
    - https://pages.nist.gov/800-63-3/sp800-63a.html
    - https://pages.nist.gov/800-63-3/sp800-63b.html
33. A. Hang, A. De Luca, H. Hussmann (2015). *I Know What You Did Last Week! Do You? Dynamic Security Questions for Fallback Authentication on Smartphones.* CHI 2015. https://www.medien.ifi.lmu.de/pubdb/publications/pub/hang2015chi/hang2015chi.pdf. Note: its 95.5% is an accuracy over 22 cases, not a security rate. Link OK.
34. S. Das, E. Hayashi, J. I. Hong (2013). *Exploring Capturable Everyday Memory for Autobiographical Authentication.* UbiComp 2013. https://doi.org/10.1145/2493432.2493453. Blocks scripts.
35. J. Bonneau, E. Bursztein, I. Caron, R. Jackson, M. Williamson (2015). *Secrets, Lies, and Account Recovery: Lessons from the Use of Personal Knowledge Questions at Google.* WWW 2015. https://research.google.com/pubs/archive/43783.pdf. Link OK.
36. S. Schechter, A. J. B. Brush, S. Egelman (2009). *It's No Secret: Measuring the Security and Reliability of Authentication via "Secret" Questions.* IEEE S&P 2009. https://doi.org/10.1109/SP.2009.11. Only the abstract was read, on the Microsoft Research page (https://www.microsoft.com/en-us/research/?p=157087), on 4 Dec: "Participants forgot 20% of their own answers within six months." Checked in findings/attack-model.verify.md. The full paper was not opened, so the report quotes this one number only. The DOI page blocks scripts.
37. E. S.-S. Chan, A. C.-F. Chan (2026). *LLM-Assisted Authentication and Fraud Detection.* arXiv:2601.19684. https://arxiv.org/abs/2601.19684. Checked in findings/prior-art.verify.md; link OK.
38. S. G. Abbas, D. Xu (2026). *Trust Me, I'm Your Developer: Self-Issued Authentication in Large Language Models.* arXiv:2609.03247. https://arxiv.org/abs/2609.03247. Checked in findings/prior-art.verify.md; link OK.
39. Kyndryl, Inc. (inventors C. A. Rodriguez Bravo et al.). *Generative Artificial Intelligence (AI) Driven Conversational Authentication.* US 2026/0105132 A1, filed 16 Oct 2024, published 16 Apr 2026. https://patents.google.com/patent/US20260105132A1/en. Link OK.
40. Dasha. *Knowledge-based authentication: voice agent architecture* (blog). https://dasha.ai/blog/knowledge-based-authentication-voice-ai. Link OK.
41. The cloud voice service. *Caller Authentication For Voice Agents: 5 Secure Methods* (blog). https://elevenlabs.io/blog/designing-secure-caller-identity-authentication-flows-for-voice-agents. Link OK.
42. UKHospitality (Aug 2026). *Guest Security: Principles and Good Practice*, pp. 12–13 and p. 18 (the report quotes p. 18: people not on the booking "may possess booking information"). https://www.ukhospitality.org.uk/wp-content/uploads/2026/08/FINAL-UKHospitality-Guest-Security-Principles-and-Good-Practice.pdf. Checked in findings/prior-art.verify.md and attack-model.verify.md; link OK.

### Statistics

43. A. Wald (1945). Sequential tests of statistical hypotheses. *Annals of Mathematical Statistics* 16(2):117–186. https://doi.org/10.1214/aoms/1177731118. Not opened during the event; link OK.
44. J. Ville (1939). *Étude critique de la notion de collectif.* Gauthier-Villars, Paris. Not opened during the event.
45. E. B. Wilson (1927). Probable inference, the law of succession, and statistical inference. *Journal of the American Statistical Association* 22(158):209–212. https://doi.org/10.1080/01621459.1927.10502953. This is the source of the Wilson 95% intervals used in the evaluation. Not opened during the event; blocks scripts.

### Swiss law and guidance

46. Swiss Confederation. *Federal Act on Data Protection (FADP)* of 25 Sep 2020, SR 235.1. The English text is not binding; the German DSG is. https://www.fedlex.admin.ch/eli/cc/2022/491/en. The version of 1 Sep 2023 cited by FACTS.md (E1) is at https://www.fedlex.admin.ch/filestore/fedlex.data.admin.ch/eli/cc/2022/491/20230901/en/html/fedlex-data-admin-ch-eli-cc-2022-491-20230901-en-html.html. Articles cited in the research and in FACTS.md: 5 lit. c (no. 4), 6 (paras 3, 4, 6 and 7(a)), 19, 21, 22 and 31. Checked in findings/privacy-law.verify.md; saved copy in the research data (ws05); both links OK.
47. Federal Council (2017). *Botschaft zum Bundesgesetz über die Totalrevision des Bundesgesetzes über den Datenschutz*, BBl 2017 6941, pp. 7027–7028. https://www.fedlex.admin.ch/filestore/fedlex.data.admin.ch/eli/fga/2017/2057/de/pdf-a/fedlex-data-admin-ch-eli-fga-2017-2057-de-pdf-a.pdf. Read in findings/consent-at-scan.md; link OK.
48. Swiss Confederation. *Verordnung über Zulassung, Aufenthalt und Erwerbstätigkeit (VZAE)*, SR 142.201, Art. 18. https://www.fedlex.admin.ch/eli/cc/2007/759/de#art_18. Checked in findings/privacy-law.verify.md; link OK.
49. Canton of Basel-Stadt. *Gastgewerbegesetz (GGG)*, SG 563.100, § 35(1) "Gästekontrolle". https://www.gesetzessammlung.bs.ch/app/de/texts_of_law/563.100. Read in findings/privacy-law.md and stay-data-reality.md; link OK.
50. FDPIC (EDÖB) (Sep 2009). *Leitfaden zu biometrischen Erkennungssystemen*, v1.0. https://www.edoeb.admin.ch/dam/de/sd-web/aPSaA7DAZbYu/leitfaden_zu_biometrischenErkennungssystemen_DE.pdf. Saved copy in the research data (ws05); link OK. This is the 2009 guide, not necessarily the FDPIC's current position.
51. FDPIC (EDÖB). *Ergänzung zu Punkt 3.2.3 über die Datenspeicherung bei biometrischen Verfahren.* https://www.edoeb.admin.ch/dam/de/sd-web/THVqKIjgNeXd/ergaenzung_zu_punkt323ueberdiedatenspeicherungbeibiometrischenve_DE.pdf. Link OK.

### EU law and guidance

52. European Union. *Regulation (EU) 2016/679 (General Data Protection Regulation).* https://eur-lex.europa.eu/eli/reg/2016/679/oj (also https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32016R0679). Articles cited in the research and in FACTS.md include 5, 9, 22(3) and 25. FACTS.md (E2) reads Art. 9 on the unofficial site https://gdpr-info.eu/art-9-gdpr/ (link OK). Saved copy in the research data (ws05); the EUR-Lex link blocks scripts.
53. EDPB. *Guidelines 3/2018 on the territorial scope of the GDPR (Article 3)*, version after public consultation, Example 16. https://www.edpb.europa.eu/sites/default/files/files/file1/edpb_guidelines_3_2018_territorial_scope_after_public_consultation_en_1.pdf. Link OK.
54. EDPB. *Guidelines 3/2019 on processing of personal data through video devices*, version 2.0, para. 86. https://www.edpb.europa.eu/system/files/documents/files/file1/edpb_guidelines_201903_video_devices_en_0.pdf. Link OK.
55. EDPB. *Guidelines 05/2020 on consent under Regulation 2016/679*, paras 79 and 81. https://www.edpb.europa.eu/system/files/documents/files/file1/edpb_guidelines_202005_consent_en.pdf. Link OK.
56. EDPB (2024). *Opinion 11/2024 on the use of facial recognition to streamline airport passengers' flow*, para. 21. https://www.edpb.europa.eu/system/files/2024-05/edpb_opinion_202411_facialrecognitionairports_en.pdf. Checked in findings/id-photo.verify.md; link OK.
57. Article 29 Working Party. *Guidelines on Data Protection Impact Assessment (WP248 rev.01)*, endorsed by the EDPB. https://ec.europa.eu/newsroom/article29/items/611236. Checked in findings/id-photo-law.verify.md; link OK.
58. CJEU. *C-61/19 Orange România*, judgment of 11 Nov 2020, paras 35 and 38. https://curia.europa.eu/juris/liste.jsf?num=C-61/19. The copy read was hosted by the Greek data protection authority: https://collab.dpa.gr/wp-content/uploads/2023/07/CJEU_C-61.19-Orange-Romania_en.pdf. Checked in findings/consent-timing.verify.md; link OK.
59. European Union. *Regulation (EU) 2024/1689 (Artificial Intelligence Act)*, Art. 50 and Annex III.
    - Official text: https://eur-lex.europa.eu/eli/reg/2024/1689/oj. Blocks scripts.
    - Secondary mirror that was read: https://artificialintelligenceact.eu/article/50/ and https://artificialintelligenceact.eu/annex/3/. Links OK.
60. European Union (2026). *Regulation (EU) 2026/1744 amending the AI Act* ("AI Omnibus"), OJ L 2026/1744, published 24 Jul 2026. Known only through a law-firm summary quoted in findings/privacy-law.verify.md; the official text was not opened and no URL was recorded. The technical report does not cite it.

### Identity-document copies at hotels

61. CNIL. *Un hôtelier peut-il faire une copie de ma pièce d'identité ?* https://www.cnil.fr/fr/cnil-direct/question/un-hotelier-peut-il-faire-une-copie-de-ma-piece-didentite. Checked in findings/id-photo-law.verify.md; link OK.
62. AEPD (17 Jun 2025). Press note on copies of ID documents in lodging. https://www.aepd.es/prensa-y-comunicacion/notas-de-prensa/aepd-informa-de-que-no-esta-permitido-solicitar-copia-dni-o-pasaporte-en-hospedajes. Read in findings/consent-at-night.md; link OK.
63. Garante per la protezione dei dati personali (2026). *Nota di chiarimento in materia di trattamento dei documenti di identità degli ospiti.* https://www.garanteprivacy.it/home/docweb/-/docweb-display/print/10244289. Read in findings/consent-at-night.md; link OK.
64. Germany. *Personalausweisgesetz (PAuswG)*, § 20. https://www.gesetze-im-internet.de/pauswg/__20.html. Checked in findings/id-photo-law.verify.md; link OK.

### Face recognition background (the option we did not build)

65. Y. Shi, A. K. Jain (2018). *DocFace+: ID Document to Selfie Matching.* arXiv:1809.05620, Table 7. https://arxiv.org/abs/1809.05620. Checked in findings/id-photo.verify.md; link OK.
66. H. Otroshi Shahreza, S. Marcel (2025). *Benchmarking Multimodal Large Language Models for Face Recognition.* arXiv:2510.14866, Table 1. https://arxiv.org/abs/2510.14866. Checked in findings/face-chat.verify.md; link OK.
67. K. Narayan, V. VS, V. M. Patel (2025). *FaceXBench: Evaluating Multimodal LLMs on Face Understanding.* arXiv:2501.10360. https://arxiv.org/abs/2501.10360. Checked in findings/face-chat.verify.md; link OK.
68. D. Tang, Z. Zhou, Y. Zhang et al. (2018). *Face Flashing: a Secure Liveness Detection Protocol based on Light Reflections.* NDSS 2018; arXiv:1801.01949. https://arxiv.org/abs/1801.01949. Link OK.
69. M. Ngan, P. Grother, K. Hanaoka (2020). *NISTIR 8311*: face recognition accuracy with masks (Ongoing FRVT Part 6A). https://doi.org/10.6028/NIST.IR.8311. Checked in findings/attack-model.verify.md. The DOI resolves, but the NIST page answered "Service Unavailable" at 18:10.
70. NIST (2022). *NIST IR 8439*: face recognition and twins. Full title not recorded. https://doi.org/10.6028/NIST.IR.8439. Checked in findings/id-photo.verify.md. The DOI resolves, but the NIST page answered "Service Unavailable" at 18:10.

### Added from pitch/FACTS.md (numbering continues so that [1]-[70] stay stable)

71. Apertus project (17 Sep 2026). *Inference Ecosystem*, the Apertus 1.5 release article. https://apertus-ai.org/articles/2026-09-apertus-1-5-ga/. FACTS.md F3, F4. Link OK.
72. Hotelstars Union. *Kriterienkatalog 2025–2030*, German edition (DEHOGA, as of 13 Nov 2025), pp. 4–5, criteria 25–29. https://www.hotelstars.eu/fileadmin/GERMANY/dokumente_downloads/Kriterienkatalog_2025-2030_DE_Stand-20251113.pdf. FACTS.md A3. Link OK.
73. Unia. *Arbeitszeitkalender Gastgewerbe 2026*. https://unia.ch/fileadmin/user_upload/Beruf-Branchen/Gastgewerbe/2026_Arbeitszeitkalrender_Gastgewerbe.pdf. FACTS.md A6. Link OK.
74. SECO. *Nacht- und Sonntagsarbeit*. https://www.seco.admin.ch/de/nacht-und-sonntagsarbeit. FACTS.md A7. Link OK.
75. BSV (as of 1 Jan 2026). *Ratgeber Sozialversicherungen: Ein praktischer Leitfaden für KMU*, contribution table on p. 8. https://www.bsv.admin.ch/dam/de/sd-web/CEMzEhplKCJn/d_kmu_2026_def.pdf. FACTS.md A8. Link OK.
76. Hotelier Systems. *Guest Room Access* (staff training page, "Updated November 2026"). https://www.hoteliersystems.com/hotel-staff-training/guest-room-access. FACTS.md C3. Blocks scripts.
77. Inside Edition (3 May 2023). *Hotel Horror Stories: How Easy Is It to Get Another Room's Key Card?* A staged test. https://insideedition.com/hotel-horror-investigation-reveals-how-easy-it-can-be-to-get-key-card-to-another-room-without-81238. FACTS.md C4. Checked in findings/attack-model.verify.md; link OK. No longer cited in the technical report (it was cut for length); the pitch fact sheet still uses it.
78. Vouch. *AVA documentation: guest lost-key flow*. https://ava-docs.vouchconcierge.com/configure/security/guest-lost-key-flow. FACTS.md C5. Checked in findings/stay-check.verify.md; link OK.
79. Hack Apertus. *Basel* event page. https://hackapertus.ch/regions/basel-hack. Event rules are summarised in findings/rules.md. Link OK.
80. distil labs. *Supported models*. https://docs.distillabs.ai/reference/supported-models. This page supports the statement in 07-models.md §7.6 that Apertus is not in their catalogue. Link OK.
81. MDN. *Using the Web Speech API*. https://developer.mozilla.org/en-US/docs/Web/API/Web_Speech_API/Using_the_Web_Speech_API. The page warns that, "depending on the browser, your audio might be sent to a server-based recognition service" (findings/rules.md). Link OK.
82. Helbling. Slides for the event: the challenge slides and `2_Helbling.pdf` (16 slides). Posted to participants and not public; FACTS.md B2 and J9. They are listed here because FACTS.md cites them.

### Project sources (not web references)

These files are cited as evidence in the report.

**In this repository:**
- `challenge_description.md`: the Helbling challenge text.
- `pitch/FACTS.md`: the verified fact sheet for the pitch; entry IDs such as A3.
- `src/hemy/config.py`: decision bars, weight cap, question and session limits.
- `docs/CONTRACT.md`: build contract, runtime settings and Apertus settings measured on 4 Dec.
- `docs/FINETUNE.md`: fine-tuning and the baseline measurements.
- `docs/PORTER-EVAL.md`: porter check; not blind.
- `docs/PROMPTS-CHANGELOG.md`.
- `docs/eval/*.md` and `pitch/data/results/*.json`, merged by `src/tools/eval/merge_results.py` into `pitch/data/results.json`: evaluation results, the checkers' recounts (`checks`) and the code hashes of each run (`provenance`). The report's numbers are bound from this file by `src/tools/report/bind_results.py`.
- `src/data/eval/`: raw data of every evaluation section and of the checkers (`check*`), and the editor's rulings on wording (`editor/editorial.json`).
- `docs/report/sources/`: copies of files that the report cites and that were outside the repository: `T1-killtest/` (the morning tests on Apertus 8B, team note [T1]), `T2-earlier-bench/` ([T2]), `T3-laptop-benchmark/`, `finetune-run2/` (the comparison of the adapter with the base, with checksums) and `server_log_speed.txt` (generation speed from the model server's log).
- `docs/report/07-models.md`: every model, with revisions and licences. `docs/report/06-reproducibility.md`: every command.
- `src/data/finetune/README.md`: who wrote which training data.
- `src/tools/voice/fetch_models.sh`: speech model revisions and checksums.

**In the team's project folder, not in the public repository:**
- `NOTES.md`: team log with times.
- `research/2026-12-04-night-porter-win-plan/`, including `findings/ws01`–`ws10` (its `calc/killtest_RESULTS.md`, the morning tests on Apertus 8B, is copied to `docs/report/sources/T1-killtest/`).
- `research/2026-12-04-win-plan/`: `plan-temi.md`, `id-photo-decision.md`, and `findings/*.md` with their `*.verify.md` fact checks.
- `research/2026-12-02-idea-scan/findings/ws01-rules-judging.md`.
- `plan/`: the product brief and the question design.
- Machine transcripts of two event recordings from 4 Dec: the challenge pitches and the Helbling workshop (team note [T5]). Timestamps such as "workshop 25:01" refer to these transcripts.
- The fact check of temi's documentation ([T4]) and the research note on the event rules ([T7]).
- The Helbling slides posted in the event's Helbling channel on 4 Dec.

The fact-check files (`*.verify.md`) named in the entries above are in this folder and were not copied: a reader of the public repository can check each web source at its URL, but cannot see the team's check of it.
