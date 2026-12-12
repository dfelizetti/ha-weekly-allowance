# Mesada semanal no Home Assistant

Controle de mesada por tarefas, compartilhado entre os pais pelo app do HA.

## Como funciona

* Valor cheio da semana (ex.: R$20) se todas as tarefas forem feitas.
* Cada tarefa feita vale igual: `valor = valor_cheio × feitas / possíveis`, arredondado **para cima em R$0,50**.
* Todo dia às 00:05 as tarefas que valem naquele dia são copiadas do cadastro para a lista da semana (ex.: `Sex 12/12: Arrumar a cama`). Dá para marcar dias anteriores.
* No dia e hora do fechamento, os celulares recebem o resumo com os botões **Pago** (registra e zera a semana) e **Revisar** (abre o painel para corrigir).
* Tudo é configurável pela UI: tarefas, dias de cada tarefa, valor, dia e hora do fechamento, lembrete e quem recebe notificação.

## Instalação

1. **Criar as listas** em Configurações > Dispositivos e serviços > Adicionar integração > *Local To do*, uma por vez, com estes nomes exatos:
   * `Mesada tarefas`
   * `Mesada semana`
   * `Mesada historico` (sem acento, para gerar `todo.mesada_historico`)
2. **Habilitar packages** no `configuration.yaml`, se ainda não estiver:
   ```yaml
   homeassistant:
     packages: !include_dir_named packages
   ```
3. **Copiar** `packages/mesada.yaml` para a pasta `packages/` do HA.
4. Ferramentas de desenvolvedor > Verificar configuração, depois **reiniciar**.
5. **Criar o painel**: Configurações > Painéis > Adicionar painel > Novo painel do zero, URL `mesada`. Editar > Editor de configuração bruta > colar `dashboard/mesada.yaml`.
6. **Configurar** na aba *Configurar* do painel:
   * Valor da semana: `20`
   * Dia e hora do fechamento
   * Notificar: `notify.mobile_app_celular_1,notify.mobile_app_celular_2` (nomes em Ferramentas de desenvolvedor > Ações, buscando `notify.mobile_app`)
   * Lembrete: ligar e escolher a hora, se quiser
7. **Cadastrar as tarefas** e tocar em *Gerar tarefas de hoje*.

## Cadastro de tarefas

| Nome (item) | Descrição | Vale em |
|---|---|---|
| Arrumar a cama | *(vazio)* | todos os dias |
| Lição de casa | `seg,ter,qua,qui,sex` | dias de semana |
| Ajudar na louça | `sab,dom` | fim de semana |

Marcar uma tarefa como concluída no cadastro pausa a tarefa. Tarefa nova ou editada vale a partir do dia seguinte (ou na hora, pelo botão *Gerar tarefas de hoje*).

## Comportamentos importantes

* **Só zera depois do Pago.** Se ninguém tocar em Pago, a semana segue acumulando até alguém fechar (pela notificação ou pelo botão no painel).
* **Fechou atrasado?** O cálculo usa tudo que está na lista da semana. O valor nunca passa do valor cheio.
* **Os dois tocaram em Pago?** O segundo toque não faz nada: a lista já está vazia.
* **HA desligado à meia noite?** As tarefas do dia são geradas quando ele liga de novo, sem duplicar.
* **Os valores dos helpers** (valor, dia, hora, notificar) começam vazios ou no mínimo depois da instalação. Configure no passo 6.

## Arquivos

* `packages/mesada.yaml`: helpers, scripts, sensor e automações
* `dashboard/mesada.yaml`: painel com as abas Semana, Configurar e Histórico
