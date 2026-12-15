# Decky-Sage 0.4.2

- **Um chat por jogo:** ao abrir um jogo, o chat dele abre sozinho; sem jogo, volta o chat geral. Limpar apaga só o chat atual.
- **Aparelho correto:** o modelo recebe sempre o aparelho real (nome, SteamOS, tela, RAM) e não presume mais Steam Deck.
- **Contexto completo:** medições e configurações enviadas ficam no chat, e as perguntas seguintes ainda as enxergam.
- **Atalhos:** novo “Como isto funciona?” e “O que é isso na tela, e o que ela faz?”; cada atalho agora instrui a IA sobre o print.
- **Analisar desempenho:** sem log do MangoHud, aparece o aviso com Copiar, Configurar automaticamente, Reiniciar jogo, “Já reiniciei, analisar” e “Continuar sem FPS”.
- **MangoHud automático:** altera as opções de inicialização do jogo e restaura as originais ao fim da análise. A pasta do log é criada e o HUD fica oculto nos prints.
- **Sem ruído:** logs antigos da pasta do plugin são apagados antes de cada medição; fica só o do jogo aberto.
