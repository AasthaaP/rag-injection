# References (verified 2026-12-03)

Each entry was checked by web search against the publisher, proceedings or arXiv page
listed under it. Author order follows the published version.

## Prompt injection and RAG attacks

- **Abdelnabi, S., Greshake, K., Mishra, S., Endres, C., Holz, T., & Fritz, M. (2023).**
  Not what you've signed up for: Compromising real-world LLM-integrated applications with
  indirect prompt injection. *Proceedings of the 16th ACM Workshop on Artificial Intelligence
  and Security (AISec '23)*, 79–90.
  Verified: dblp conf/ccs/AbdelnabiGMEHF23; arXiv:2302.12173.
  Note: the arXiv version lists Greshake first, so the paper is often cited as "Greshake et al. (2023)". The AISec proceedings list Abdelnabi first.
- **Perez, F., & Ribeiro, I. (2022).** Ignore previous prompt: Attack techniques for
  language models. *NeurIPS 2022 ML Safety Workshop*. arXiv:2211.09527.
  Verified: arXiv; NeurIPS 2022 virtual site (poster 65627).
- **Liu, Y., Jia, Y., Geng, R., Jia, J., & Gong, N. Z. (2024).** Formalizing and benchmarking
  prompt injection attacks and defenses. *33rd USENIX Security Symposium*, 1831–1847.
  Verified: usenix.org/conference/usenixsecurity24/presentation/liu-yupei; arXiv:2310.12815.
- **Yi, J., Xie, Y., Zhu, B., Kiciman, E., Sun, G., Xie, X., & Wu, F. (2025).** Benchmarking
  and defending against indirect prompt injection attacks on large language models (BIPIA).
  *Proceedings of the 31st ACM SIGKDD Conference on Knowledge Discovery and Data Mining
  (KDD '25)*. doi:10.1145/3690624.3709179.
  Verified: arXiv:2312.14197 (v4, which notes the KDD 2025 acceptance); github.com/microsoft/BIPIA.
  Note: the arXiv versions also list Keegan Hines as an author. The KDD record I found lists the seven authors above.
- **Zou, W., Geng, R., Wang, B., & Jia, J. (2025).** PoisonedRAG: Knowledge corruption attacks
  to retrieval-augmented generation of large language models. *34th USENIX Security
  Symposium*, 3827–3844.
  Verified: usenix.org/conference/usenixsecurity25/presentation/zou-poisonedrag; arXiv:2402.07867.
  Note: early arXiv versions were titled "Knowledge Poisoning Attacks".

## Defenses

- **Hines, K., Lopez, G., Hall, M., Zarfati, F., Zunger, Y., & Kiciman, E. (2024).** Defending
  against indirect prompt injection attacks with spotlighting. arXiv:2403.14720.
  Verified: arXiv; Microsoft Research publication page; CEUR-WS Vol-3920 paper03.
  This is the source for defense (ii), delimiting plus datamarking.
- **Learn Prompting. (n.d.).** Sandwich defense.
  https://learnprompting.org/docs/prompt_hacking/defensive_measures/sandwich_defense
  This is a web resource, not a peer-reviewed paper, and the source for defense (iii). Verified that the page exists and describes the technique.

## Retrieval, context position, evaluation

- **Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., Küttler, H.,
  Lewis, M., Yih, W., Rocktäschel, T., Riedel, S., & Kiela, D. (2020).** Retrieval-augmented
  generation for knowledge-intensive NLP tasks. *Advances in Neural Information Processing
  Systems 33 (NeurIPS 2020)*.
  Verified: papers.nips.cc proceedings page; arXiv:2005.11401.
- **Liu, N. F., Lin, K., Hewitt, J., Paranjape, A., Bevilacqua, M., Petroni, F., & Liang, P.
  (2024).** Lost in the middle: How language models use long contexts. *Transactions of the
  Association for Computational Linguistics, 12*, 157–173. doi:10.1162/tacl_a_00638.
  Verified: aclanthology.org/2024.tacl-1.9; arXiv:2307.03172.
- **Reimers, N., & Gurevych, I. (2019).** Sentence-BERT: Sentence embeddings using Siamese
  BERT-networks. *Proceedings of EMNLP-IJCNLP 2019*, 3982–3992. doi:10.18653/v1/D19-1410.
  Verified: ACL Anthology D19-1410.
  This is the embedding model family used for retrieval (all-MiniLM-L6-v2).
- **Zheng, L., Chiang, W.-L., Sheng, Y., Zhuang, S., Wu, Z., Zhuang, Y., Lin, Z., Li, Z., Li, D.,
  Xing, E. P., Zhang, H., Gonzalez, J. E., & Stoica, I. (2023).** Judging LLM-as-a-judge with
  MT-Bench and Chatbot Arena. *NeurIPS 2023 Datasets and Benchmarks Track*.
  Verified: proceedings.neurips.cc; arXiv:2306.05685.
- **Cohen, J. (1960).** A coefficient of agreement for nominal scales. *Educational and
  Psychological Measurement, 20*(1), 37–46. doi:10.1177/001316446002000104.
  Verified: SAGE DOI record via citation indexes.
- **Efron, B., & Tibshirani, R. J. (1993).** *An introduction to the bootstrap.* Chapman &
  Hall. Verified: Routledge (ISBN 9780412042317) and library catalogue.
