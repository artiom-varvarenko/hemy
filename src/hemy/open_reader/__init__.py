"""The frozen open-answer reader of the core-task bench, copied byte for byte (WAVE2.md 5.4).

prompts.py and reader.py are copies of docs/core-task/bench/prompts.py and reader.py as frozen in
docs/core-task/bench/FROZEN.txt (frozen_at 2026-12-05 00:03:48 CET). Never edit them here: the product must run
the reader the blind test measured. tests/test_open_answers.py checks the hashes below and compares the prompts the
copy builds with the bench module's, byte for byte. The product sets only reader.BASE and reader.MODEL.
"""
SHA256_PROMPTS = "6d8d1c4f2f74f1a8a2d7e14b1d2392c36a879de9124b400276b55213c0d092c0"
SHA256_READER = "6119fd494e37928d0b7b7595c032223fb587b083001b522d20ad3367a58f3ab5"
SHA256_CATALOG = "bb59334281eace6a1ca8d1068f8bd46331d76309310fd4ea802f12541831e249"
