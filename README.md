# Decky-Sage

[Português](README.md) · [English](README.en.md) · [Español](README.es.md)

Assistente de IA para jogos no SteamOS, feito para o Decky Loader. Funciona com Gemini, OpenRouter e Groq, com troca automática entre eles.

> O Decky-Sage era o Decky-Gemi. Na primeira execução ele copia chave, configurações e histórico da pasta antiga.

## Capturas de tela

As fotos foram tiradas na fase Decky-Gemi, antes da troca de nome.

| | |
|---|---|
| ![Chat com print e resposta](docs/screenshots/screenshot-01-chat-print.jpg) | ![Atalhos de jogo](docs/screenshots/screenshot-02-shortcuts.jpg) |
| Pergunta com print anexado e resposta no chat | Atalhos de jogo recolhíveis e botão Sem spoilers |
| ![Questionário de configurações](docs/screenshots/screenshot-03-questionnaire.jpg) | ![Análise de desempenho](docs/screenshots/screenshot-04-performance.jpg) |
| Questionário de melhores configurações | Análise de desempenho com selo do jogo e cabeçalho fixo |

## Recursos

- Chat no menu rápido e em tela cheia, com o jogo aberto em destaque no topo.
- **Um chat por jogo**: ao abrir um jogo, o chat dele abre sozinho; ao voltar, a conversa continua de onde parou, até você tocar em Limpar. Sem jogo aberto, vale o chat geral. A IA recebe só um resumo curto das últimas mensagens, para gastar menos cota.
- Perguntas por texto, por **áudio** (gravação via PipeWire/PulseAudio) e com **print** da tela anexado, que é apagado do aparelho depois do envio.
- Atalhos de jogo, que tiram o print sozinhos: O que é isso na tela, e o que ela faz?, Como isto funciona?, Para onde vou agora?, Como vencer isto?, Qual o próximo objetivo?
- Toda pergunta informa o aparelho real à IA (nome, SteamOS, tela e RAM), então as respostas servem para o seu modelo, não só para o Steam Deck.
- **Melhores configurações**: questionário por jogo (resolução, FPS alvo de 30 a 120, framegen, FSR 4 mod, prioridade) com TDP sugerido na resposta.
- **Analisar desempenho**: mede CPU, GPU, temperaturas, fan, consumo e bateria pelo tempo que você escolher (de 20 s a 10 min), com tendência ao longo da medição, junto com o **FPS e o 1% low do MangoHud**. Você informa a meta de FPS, o upscale (nenhum, FSR ou FSR 4 mod) e o framegen; a IA compara com o medido, aponta o gargalo, avalia o upscale e o framegen e sugere o melhor Proton.
- A análise calcula achados objetivos (temperatura de 90 °C ou mais, FPS abaixo da meta, engasgos, GPU saturada, CPU limitando, limite de energia, RAM cheia) e a IA sugere ajustes por efeito esperado. Consulta o resumo do **ProtonDB** do jogo (nível, nota e relatos) e tem um botão para abrir a página.
- Estilo de resposta (Curta, Normal ou Detalhada) e modo Sem spoilers.
- **Troca automática de modelo e de IA** quando a cota acaba, com aviso no chat e opção de escolher outro modelo.
- Botões Parar, Copiar e notificação quando a resposta chega com o menu fechado.
- **Mensagens automáticas editáveis** (aba Geral das Configurações): até 20, com restauração das padrão e print opcional nas criadas por você. Melhores configurações e Analisar desempenho são fixas.
- Idiomas: português, inglês e espanhol (automático pelo Steam ou escolhido em Configurações).

## Instalação

1. Baixe o ZIP da última release.
2. No Decky, use **Instalar plugin de ZIP** e escolha o arquivo.

## Chave da API

Obtenha uma chave grátis em https://aistudio.google.com/apikey e cole em **Configurações → Chave da API**. Também dá para importar um `.ini` em Downloads:

```
GEMINI_API_KEY=sua_chave
GEMINI_MODEL=gemini-3.8-flash
```

No plano grátis o Google pode usar o conteúdo das perguntas para melhorar os produtos, e há limite diário por modelo. A busca Google do Gemini fica desligada por padrão.

## IAs extras e fallback

No **+** das Configurações, adicione OpenRouter e Groq (chave digitada ou `.ini` com `OPENROUTER_API_KEY` / `GROQ_API_KEY`). Sem cota, erro ou demora, o plugin passa para a próxima, na ordem definida em **Ordem de fallback**. Áudio e Busca Google só no Gemini; Groq é somente texto. Nos planos grátis, perguntas e prints podem ser registrados ou usados pelos modelos.

## MangoHud na análise de desempenho

O FPS real vem do log do MangoHud, então ele é obrigatório para analisar. Se não estiver ativo no jogo aberto, o plugin avisa antes de iniciar e oferece **Configurar e reiniciar jogo**:

- O jogo precisa fechar e abrir de novo. O plugin pergunta se você já salvou antes de reiniciar.
- O MangoHud é encaixado nas opções de inicialização que o jogo já tem, sem apagar nada. Quem preferir pode usar o botão **Copiar** e colar o comando à mão.
- Depois de cada análise o log é esvaziado, então dá para mudar a configuração e analisar de novo sem reiniciar.
- Ao fechar ou reiniciar o jogo, as opções originais voltam e o log é apagado.

## Roadmap

**Entregue**
- [x] Chat no menu rápido e em tela cheia; áudio; print; histórico
- [x] Atalhos de jogo, questionário de configurações e análise de desempenho
- [x] Troca automática de modelo e estilo de resposta
- [x] Português, inglês e espanhol
- [x] Renomeado para Decky-Sage, com migração dos dados
- [x] Estrutura de vários provedores, mantendo o Gemini como padrão
- [x] OpenRouter e Groq com fallback automático
- [x] Troca automática entre provedores quando a cota acabar
- [x] Um chat por jogo
- [x] Configurações salvas por jogo
- [x] FPS e 1% low pelo log do MangoHud na análise de desempenho
- [x] Achados objetivos, ajustes sugeridos e resumo do ProtonDB

**Próximos passos**
- [ ] Provedores compatíveis com a API da OpenAI, com opções de plano grátis a confirmar
- [ ] Transcrição de áudio para provedores sem entrada de áudio
- [ ] Publicação na loja do Decky

**Ideias**
- [ ] Exportar o histórico de conversas

## Créditos

by Havok027
