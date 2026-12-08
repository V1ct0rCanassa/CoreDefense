# Core Defense x86 v1.3 — 27/11/2026

## Instalação
Extraia em uma pasta nova e execute JOGAR.bat no Windows com DOSBox-X já instalado. CORE.COM está incluído. Não substitua a versão ARM.

## Alterações sobre a v1.1
- HD: rotação automática por quatro quadrantes a cada 55 ticks de combate (~3 s em 1x); o tiro no braço carregado escolhe outra trilha, priorizando a mais ocupada entre as alternativas (peso 5 para chefe), ou avança uma se nenhuma estiver ocupada. Fica nessa posição por 146 ticks (~8 s); volta a girar imediatamente depois. Indicador TRILHA 1–4 e realce ciano permanecem. A repetição da mesma trilha era permitida na v1.1; não foi possível reproduzir o travamento observado no DOSBox.
- SSD: queima após três ondas concluídas com torre presente, não mais duas. Controlador carregado zera o desgaste de todos os soquetes e remove as travas; uma torre destruída não volta automaticamente. Marcadores amarelos/laranja conforme paleta (primeiro desgaste) e vermelhos (segundo); X nos queimados. Ransomware e Cryptolocker travam temporariamente, não causam desgaste permanente adicional. A carga do controlador permanece 180 ticks.
- Chefes: velocidades base em unidades de 1/16 pixel por tick: Keylogger 4, Memory Leak 9, Fragmentador 6, Cryptolocker 4, Minerador 4, Zero-Day 4. Minerador a meia vida: 5. RAM e HD preservados. HP, dano e demais ataques não foram alterados, exceto a retirada de desgaste adicional do Cryptolocker.
- Habilidades: aviso ciano separado do aviso do mapa por 55 ticks de jogo após uso bem-sucedido, com nome e efeito. Novo uso substitui o aviso anterior. Efeitos temporários continuam 100 ticks, antivírus instantâneo. Sem aviso de sucesso em tentativa inválida.
- Guia: cinco páginas, incluindo duas páginas de chefes com sprites e HP. A/D, setas ou Enter navegam, Q/Esc volta.
- Mantidas as correções anteriores de Teclado, GPU e velocidade 2x. Textos de introdução e README sincronizados.

## Testes no DOSBox-X
1. HD: entre em combate, confira as quatro trilhas (uma a cada ~3 s). Atire no braço quando carregado; confirme mudança de posição, pausa de ~8 s e retorno à rotação.
2. SSD: sobreviva três ondas sem reparo para verificar queima; teste reparo após uma ou duas ondas e também em soquete queimado. Repare durante a onda antes de chegar ao limite.
3. Chefes: use # na preparação para comparar a velocidade em 1x; $ ajuda nos testes de torres.
4. Habilidades: use 1–4 durante combate, em fase em que estejam disponíveis, e veja os avisos separados dos alertas de mapa.
5. Guia: percorra cinco páginas e retorne ao menu.

Os testes dirigidos não substituem uma partida real. A dificuldade e o desempenho precisam de confirmação no DOSBox-X/Pi. Para compilar independentemente, use NASM (COMPILAR.bat ou COMPILAR.sh).


## V1.4 — Sprite PATCH
Espada vertical 8×8, com lâmina prateada, guarda e cabo marrom, no HUD e guia. Nenhuma alteração de regras ou velocidades.
