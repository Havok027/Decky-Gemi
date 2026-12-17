# Decky-Sage 0.4.17

- **Nova IA: OrcaRouter.** DeepSeek V4.1 Flash grátis (texto e print) e GLM-5.3 Flash grátis (texto). Fica por último no fallback porque a cota grátis é pequena e há limite de tamanho por pedido; se recusar, o plugin passa para a próxima.
- **OpenRouter só grátis:** novos nemotron-3-nano-omni (print + texto), nemotron-3-ultra e glm-5.3 (só texto). Kimi K3 e DeepSeek V4.1 Flash não têm variante grátis ali; qualquer DeepSeek ou Kimi `:free` que a API listar entra sozinho.
- **Roteamento por modalidade:** print vai só para modelos com visão; modelos só de texto entram nas perguntas sem print.
- **Áudio:** continua indo bruto só para o Gemini. Sem Gemini disponível (sem chave ou sem cota), o Whisper (`whisper-large-v3-turbo`, Groq) transcreve e o texto segue para as demais IAs. Áudio bruto nunca é enviado a modelos sem suporte a áudio.
- Novo marcador no seletor: 📝 só texto. README com a ordem do fallback, modelos e modalidades.
