# Decky-Sage 0.4.11

- **Histórico por IA:** em Configurações, cada IA (Gemini, OpenRouter e Groq) tem o ajuste "Mensagens anteriores enviadas à IA", de 0 a 8, padrão 4. Com 0, só a pergunta atual é enviada. Se uma IA falhar e outra assumir, a nova recebe o histórico no tamanho que você definiu para ela.
- **OpenRouter em ordem de qualidade:** os modelos aparecem do melhor para o pior, e o novo padrão é o primeiro da lista. O `openrouter/free`, que sorteia o modelo, passa a ser o último recurso (marcado com 🎲). Sua escolha manual continua valendo primeiro.
- **Groq:** a ordem da fila segue a lista (do melhor para o pior), e o corte de mensagens que não tinha efeito foi removido.
