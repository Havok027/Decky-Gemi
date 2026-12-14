# Decky-Sage 0.3.1

- **Claude sem API paga:** agora roda o Claude Code do próprio aparelho, com a sua conta. Em Configurações → Claude: instalar, entrar (link de login + código) e testar a conexão.
- **Erros do Gemini:** servidor ocupado (500/503/529) ou demora passam a tentar de novo e, com a troca automática ligada, vão para o próximo modelo. A mensagem mostra o código do erro. Tempo de espera maior (90 s).
- **MangoHud:** o plugin acha a pasta do log pelo `output_folder` do `MangoHud.conf`, pelas variáveis e pelas pastas comuns. Sem log, a análise de desempenho mostra o comando de inicialização, sem gastar tokens. Mede também o uso de GTT.
- **Interface:** margem esquerda menor no chat do menu rápido e ajuste de altura mais estável.
