# Decky-Sage

[Português](README.md) · [English](README.en.md) · [Español](README.es.md)

Assistente de IA para jogos no SteamOS, feito para o Decky Loader. Hoje funciona com o Gemini; o plano é aceitar outros modelos (veja o roadmap).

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
- Perguntas por texto, por **áudio** (gravação via PipeWire/PulseAudio) e com **print** da tela anexado, que é apagado do aparelho depois do envio.
- Atalhos de jogo, que tiram o print sozinhos: O que é isso na tela?, Para onde vou agora?, Como vencer isto?, Qual o próximo objetivo?
- **Melhores configurações**: questionário (resolução, FPS alvo de 30 a 120, framegen, FSR 4 mod, prioridade) com TDP sugerido na resposta.
- **Analisar desempenho**: mede CPU, GPU, temperaturas, fan, consumo e bateria por 20 s, identifica o Proton em uso; o Gemini aponta o gargalo e sugere o melhor Proton.
- Estilo de resposta (Curta, Normal ou Detalhada) e modo Sem spoilers.
- **Troca automática de modelo** quando a cota acaba, com aviso no chat e opção de escolher outro modelo.
- Botões Parar, Copiar e notificação quando a resposta chega com o menu fechado.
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

## Roadmap

**Entregue**
- [x] Chat no menu rápido e em tela cheia; áudio; print; histórico
- [x] Atalhos de jogo, questionário de configurações e análise de desempenho
- [x] Troca automática de modelo e estilo de resposta
- [x] Português, inglês e espanhol
- [x] Renomeado para Decky-Sage, com migração dos dados

**Próximos passos**
- [ ] Estrutura de vários provedores, mantendo o Gemini como padrão
- [x] OpenRouter e Groq com fallback automático
- [ ] Provedores compatíveis com a API da OpenAI, com opções de plano grátis a confirmar
- [ ] Transcrição de áudio para provedores sem entrada de áudio
- [ ] Troca automática entre provedores quando a cota acabar
- [ ] Publicação na loja do Decky

**Ideias**
- [ ] Perfis de configurações salvos por jogo
- [ ] Atalhos diferentes por gênero de jogo
- [ ] Mais métricas na análise de desempenho, como FPS e 1% low pelo log do MangoHud
- [ ] Exportar o histórico de conversas

## Créditos

by Havok027
