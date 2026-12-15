# Decky-Sage 0.4.5

- **Tempo de análise à escolha:** 20 s, 1 min, 3 min, 5 min ou 10 min (padrão 1 min, lembrado). A IA recebe também percentil 95, tendência do começo ao fim e 0.1% low do FPS, para ver quedas e superaquecimento ao longo do tempo.
- **Opções de inicialização grandes:** o MangoHud entra por um comando curto (`~/.dsmango`), sem reescrever o resto do comando do jogo. O app confere se o Steam aceitou e, se não, volta ao original e avisa.
- **Meta de FPS:** a análise pede o FPS alvo, a resolução, o upscale (nenhum, FSR ou FSR 4 mod) e o framegen, salvos por jogo. A IA compara o medido com a meta e avalia se o upscale e o framegen ajudam.
- **MangoHud obrigatório:** sem ele a análise não roda. O aviso vem antes de iniciar e o botão “Configurar e reiniciar jogo” faz tudo, depois de perguntar se você já salvou.
- **Nova análise sem reiniciar:** depois de cada análise o log é esvaziado e o jogo continua gravando.
- **Sem ruído:** ao fechar ou reiniciar o jogo, as opções originais voltam e o log é apagado.
