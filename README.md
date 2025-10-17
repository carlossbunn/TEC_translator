Um tradutor entre modelos de Máquina de Turing compatíveis com o simulador online:
    http://morphett.info/turing/turing.html

Este projeto converte arquivos de máquinas de Turing entre os modelos:

Sipser (;S) → fita com início à esquerda
Duplamente Infinita (;I) → fita infinita em ambas as direções

O tradutor gera o modelo oposto mantendo o formato original das transições.

Funcionalidades
Conversão automática entre ;S e ;I
formato :
<current state> <current symbol> <new symbol> <direction> <new state>

comando para rodar:
python3 turing_translator.py entrada.in
