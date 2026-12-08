# Relatório de validação — x86 v1.3

Fontes NASM preservados; montagem mecânica com GNU binutils, conforme ferramenta da v1.1. NASM e DOSBox indisponíveis neste ambiente. Não houve partida completa. Os testes abaixo interpretam um subconjunto de instruções x86 do ELF montado e verificam o framebuffer simulado. Não validam E/S, desempenho ou equilíbrio real.

45679 CORE.COM
0000bbfb b cd_bss_end

PASS teclado: ativa, trava, gera dois bugs e destrava pelo tiro
PASS RAM: chefe 210 HP, reforco a 85 ticks
PASS HD: tiro na ponta, quadrante correto, busca congelada na preparacao
PASS SSD: quatro ondas queimam, controlador recupera completamente
PASS GPU: calor passivo, trava real, ventilacao libera e protege
PASS 2x: somente onda, volta 1x ao finalizar
PASS guia: cinco paginas renderizadas no framebuffer, navegacao e retorno
PASS HD: busca nao repete trilha; retorna a trilha ocupada quando possivel
PASS HD: tick real percorre quatro trilhas e retoma rotacao ao fim da busca
PASS HD: quatro posicoes da cabeca confirmadas no framebuffer
PASS chefes: RAM mais rapido inclusive apos furia GPU; HD preservado
PASS habilidades: quatro avisos independentes e sem aviso falso na falta de pontos
Testes direcionados concluidos. Nao substituem DOSBox/HDMI.
PASS guia: pixels de texto, sprites e cinco telas distintas
PASS teclado: destaque vermelho presente no framebuffer


## V1.4 — Sprite PATCH
Espada vertical 8×8, com lâmina prateada, guarda e cabo marrom, no HUD e guia. Nenhuma alteração de regras ou velocidades.

V1.4: testes direcionados executados novamente com sucesso; DOSBox não testado.
