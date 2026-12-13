# Decky-Gemi 0.1.20

- Troca automática de modelo (ligada por padrão): quando a cota acaba, o plugin passa para o próximo modelo da fila, avisa no chat com uma mensagem do sistema e reenvia a pergunta.
- Fila ordenada pelos melhores para jogos: 3.8 Flash, 3.7 Flash, 3.6 Flash, 3.5 Flash; depois 3.5 Flash-Lite e 3.1 Flash-Lite; por fim 2.5 Flash e 2.5 Flash-Lite.
- Sem troca automática (ou sem modelo disponível), o chat mostra a lista de modelos com OK e reenvia a mensagem.
- Ao reiniciar, volta ao modelo escolhido e vai testando; modelos sem cota voltam à fila na virada do dia no Pacífico (cotas por minuto, em 1 minuto).
- Configurações: lista de modelos por categoria e interruptor da troca automática.
