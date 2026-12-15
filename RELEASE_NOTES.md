# Decky-Sage 0.4.4

- **Análise sem suposições:** FSR 4 mod, framegen e FPS alvo só entram se você configurou aquele jogo em Melhores configurações. As respostas agora são por jogo, e o padrão é sem FSR e sem framegen.
- **Comando por sessão:** a análise só mede o FPS se o jogo aberto foi iniciado com o comando do MangoHud. Ao trocar de jogo, o aviso volta a aparecer.
- **Opções existentes preservadas:** o MangoHud é encaixado nas opções de inicialização que o jogo já tem, inclusive MANGOHUD_CONFIG e mangohud existentes.
- **Sem ruído:** ao fechar ou reiniciar o jogo, as opções originais voltam e os logs são apagados. Depois de cada análise, o log lido também é apagado. Se você editou as opções no Steam nesse meio tempo, a edição é respeitada.
