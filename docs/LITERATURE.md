# Literature survey

## Model choice

1. **Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks.** Nils Reimers, Iryna Gurevych. EMNLP-IJCNLP 2019. <https://aclanthology.org/D19-1410/>
   *Relevance:* the model family used here: sentence vectors compared by cosine; about 65 hours reduced to about 5 seconds for 10,000 sentences.
2. **MiniLM: Deep Self-Attention Distillation for Task-Agnostic Compression of Pre-Trained Transformers.** Wenhui Wang, Furu Wei, Li Dong, Hangbo Bao, Nan Yang, Ming Zhou. NeurIPS 2020. <https://arxiv.org/abs/2002.10957>
   *Relevance:* source of the compact backbone behind `all-MiniLM-L6-v2`: small and fast with little accuracy loss.
3. **Dense Passage Retrieval for Open-Domain Question Answering.** Vladimir Karpukhin, Barlas Oğuz, Sewon Min, Patrick Lewis, Ledell Wu, Sergey Edunov, Danqi Chen, Wen-tau Yih. EMNLP 2020. <https://aclanthology.org/2020.emnlp-main.550/>
   *Relevance:* dense meaning vectors beat TF-IDF/BM25 by 9 to 19 points in top-20 accuracy.
4. **BEIR: A Heterogenous Benchmark for Zero-shot Evaluation of Information Retrieval Models.** Nandan Thakur, Nils Reimers, Andreas Rücklé, Abhishek Srivastava, Iryna Gurevych. NeurIPS 2021 (Datasets and Benchmarks). <https://arxiv.org/abs/2104.08663>
   *Relevance:* BM25 is a robust baseline, so a keyword score is kept; dense models can underperform, so skill overlap is added.
5. **MTEB: Massive Text Embedding Benchmark.** Niklas Muennighoff, Nouamane Tazi, Loic Magne, Nils Reimers. EACL 2023. <https://aclanthology.org/2023.eacl-main.148/>
   *Relevance:* no embedding method dominates every task, so a small general model that fits the constraints is chosen.

## Resume-job matching

6. **conSultantBERT: Fine-tuned Siamese Sentence-BERT for Matching Jobs and Job Seekers.** Dor Lavi, Volodymyr Medentsiy, David Graus. arXiv preprint, 2021. <https://arxiv.org/abs/2109.06501>
   *Relevance:* siamese SBERT on resumes and vacancies beat TF-IDF and BERT baselines; SkillSense is the pre-trained, unsupervised version.
7. **Matching Resumes to Jobs via Deep Siamese Network.** Saket Maheshwary, Hemant Misra. WWW 2018 Companion. <https://doi.org/10.1145/3184558.3186942>
   *Relevance:* early siamese approach placing similar resumes and job descriptions close together in a semantic space.
8. **Enhancing Person-Job Fit for Talent Recruitment: An Ability-aware Neural Network Approach.** Chuan Qin, Hengshu Zhu, Tong Xu, Chen Zhu, Liang Jiang, Enhong Chen, Hui Xiong. SIGIR 2018. <https://doi.org/10.1145/3209978.3210025>
   *Relevance:* matches each job requirement to experiences and explains the fit, like the requirement-by-requirement table.
9. **Retrieving Skills from Job Descriptions: A Language Model Based Extreme Multi-label Classification Framework.** Akshay Bhola, Kishaloy Halder, Animesh Prasad, Min-Yen Kan. COLING 2020. <https://aclanthology.org/2020.coling-main.513>
   *Relevance:* job ads often leave out relevant skills; supports pairing a skill list with language-model evidence.
10. **ConFit: Improving Resume-Job Matching using Data Augmentation and Contrastive Learning.** Xiao Yu, Jinzhong Zhang, Zhou Yu. ACM RecSys 2024. <https://doi.org/10.1145/3640457.3688108>
    *Relevance:* embedding matching beats BM25 and OpenAI text-ada-002 on resume-job ranking; a path for future fine-tuning.
