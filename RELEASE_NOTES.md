# Decky-Sage 0.4.6

- **Tempo de análise à escolha:** 20 s, 1 min, 3 min, 5 min ou 10 min (padrão 1 min, lembrado). A IA recebe também percentil 95, tendência do começo ao fim e 0.1% low do FPS, para ver quedas e superaquecimento ao longo do tempo.
- **Opções de inicialização grandes:** o MangoHud entra por um comando curto (`~/.dsmango`), sem reescrever o resto do comando do jogo. O app confere se o Steam aceitou e, se não, volta ao original e avisa.
- **Meta de FPS:** a análise pede o FPS alvo, a resolução, o upscale (nenhum, FSR ou FSR 4 mod) e o framegen, salvos por jogo. A IA compara o medido com a meta e avalia se o upscale e o framegen ajudam.
- **MangoHud obrigatório:** sem ele a análise não roda. O aviso vem antes de iniciar e o botão “Configurar e reiniciar jogo” faz tudo, depois de perguntar se você já salvou.
- **Nova análise sem reiniciar:** depois de cada análise o log é esvaziado e o jogo continua gravando.
- **Sem ruído:** ao fechar ou reiniciar o jogo, as opções originais voltam e o log é apagado.
- **Achados objetivos:** o plugin calcula o que importa antes da IA (temperatura de 90 °C ou mais, FPS abaixo da meta, engasgos, FPS oscilando, GPU saturada, CPU limitando, limite de energia, RAM cheia). Sem achado, o resultado é “sem gargalo”.
- **Ajustes sugeridos:** a resposta vem em quatro partes (gargalo, ajustes por efeito esperado, ProtonDB, como conferir), com mapa fixo de padrão para ajuste.
- **ProtonDB:** o plugin busca o resumo do jogo (nível, nota e relatos) e a IA usa só para Proton e opções de inicialização, avisando que são relatos da comunidade. Botão **Abrir no ProtonDB** na análise. Se a busca falhar, a análise segue sem ele.
