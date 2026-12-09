# Guide2Achieve

Troféus estilo PlayStation para as conquistas da Steam, mostrados **por cima do jogo**, na hora em que você desbloqueia uma conquista.

- Card de troféu com **Bronze / Prata / Ouro**, calculado pela raridade global, faixa de raridade (Ultra raro, Muito raro, Raro, Comum) e porcentagem.
- **Momento Platina** quando você completa 100% de um jogo.
- **Sons próprios**, que podem ser silenciados.
- Detecção em tempo real **sem login e sem chave de API**: o app lê os arquivos que a própria Steam grava no seu computador.

> **Status:** pré-lançamento 0.1.0 para Linux com X11. Windows e Wayland ainda não são suportados.

[Começar](#como-rodar-linux) · [Painel](#painel-do-jogo-atual) · [Sala de Troféus](#sala-de-troféus) · [Contribuir](CONTRIBUTING.md) · [Licença](#licença)

## Como rodar (Linux)

Requer Linux com sessão X11, Python 3.13 ou superior, [uv](https://docs.astral.sh/uv/), Steam instalada e uma conta conectada. A interface está em português brasileiro.

Clone o repositório usando o endereço exibido no botão **Code** do GitHub e entre na pasta criada:

```bash
git clone https://github.com/Taresu/Guide2Achieve.git
cd Guide2Achieve
uv sync
uv run guide2achieve
```

O app fica no ícone da bandeja.

Para usar como comando do sistema, sem `uv run` e de qualquer pasta, instale em modo editável. Ele sempre usa o código mais recente da pasta:

```bash
uv tool install --editable .
guide2achieve
```

Depois de atualizar o código, use **Reiniciar** no menu do troféu. Pelo menu dá para ligar e desligar as notificações e o som, testar a notificação e a Platina, e ativar "Iniciar com o sistema".

## Painel do jogo atual

Abra por cima do jogo com **Ctrl+Shift+A**, com a combinação do controle (padrão: **Select + botão de cima**) ou pelo menu da bandeja → **Abrir painel**. Sem jogo aberto, o painel mostra o último jogo jogado.

- Conquistas separadas em **Bronze → Prata → Ouro** (as mais fáceis primeiro, pela raridade), ordenadas pela % global; a seção **Platina** aparece ao completar 100%. Clique no título de uma seção (ou Enter / ▼) para abrir e fechar o grupo.
- Abas **Todas / Pendentes / Obtidas / Secretas**, ordenação **Padrão / Raridade / Data / Nome** e busca, que ignora acentos e maiúsculas.
- Secretas ficam ocultas. Confirme numa delas para ver a descrição por 5 s, ou revele todas de vez.
- **Pausa automática:** pelo **teclado** (Ctrl+Shift+A, que dispara ao soltar as teclas), o app aperta **Esc** no jogo antes de abrir o painel e de novo ao fechar. Pelo **controle**, se a combinação tiver **Select ou Start**, o app não manda Esc, porque o próprio botão já pausa o jogo e fechar com a mesma combinação despausa. Pela **bandeja**, também não manda Esc. Para desligar, use "Pausar o jogo ao abrir o painel" na bandeja. Para trocar a tecla, edite `pause_key` no `settings.json`. Dica: grave uma combinação **sem** o botão de confirmar do jogo (ex.: Select + LB).

| Ação | Teclado | Controle (por posição) |
|---|---|---|
| Mover | ↑ ↓ | D-pad / analógico |
| Confirmar (recolher seção / revelar secreta / abrir dicas) | Enter ou clique | ▼ botão de baixo |
| Fechar | Esc | ▶ botão da direita |
| Trocar filtro (ou clique na aba) | Tab / Shift+Tab | LB / RB (ou ◀ ▶ no D-pad) |
| Ordenar (ou clique em "Ordenar") | F3 | ◀ botão da esquerda |
| Inverter crescente/decrescente | F2 | Start |
| Revelar todas as secretas | F4 | ▲ botão de cima |
| Buscar | digite | — |

**Dicas de como conseguir:** confirme (Enter / ▼) ou clique numa conquista para abrir o cartão de detalhes, com atalhos para **Guias da Steam**, **Vídeo no YouTube** e **Buscar na web**, todos já filtrados por aquela conquista.

**Atalho do controle:** cada controle numera os botões de um jeito (no layout Nintendo, o "Y" fica à esquerda). Em **Gravar atalho do controle…**, na bandeja, segure a combinação que preferir (2 a 4 botões) e solte. Controles ligados depois do app também são detectados.

> O atalho de teclado não é bloqueado: o jogo também recebe Ctrl+Shift+A. Para trocar o atalho, edite `panel_hotkey` em `~/.config/Guide2Achieve/settings.json`.

## Sala de Troféus

Uma janela para usar **fora do jogo**: toda a sua biblioteca, para decidir o que caçar a seguir. Abra pela bandeja (**Sala de Troféus**) ou pelo botão no painel, que só aparece quando nenhum jogo está rodando.

- **Visão geral:** perfil, contagem de 🏆🥇🥈🥉, **nível de caçador**, mais perto da Platina, mais fáceis de platinar e suas conquistas mais raras.
- **O que desbloquear a seguir:** *por jogo* (a próxima conquista mais fácil de cada jogo quase completo) ou *mais fáceis no geral* (as pendentes mais comuns da biblioteca, com a opção "só jogos que já comecei"). Use "✕" para ocultar um jogo da lista.
- **Todas as conquistas que faltam:** filtro por faixa de % global (75–100% até 0–0,1%), busca, ordenação e modos **Lista** e **Compacto**.
- **Jogos:** grade de capas com a barra por tipo. Abra um jogo para ver Bronze → Prata → Ouro e as dicas.

**Chave da Steam Web API:** na primeira vez, a Sala pede a sua chave. Gere em https://steamcommunity.com/dev/apikey, com *Domain Name* = `localhost`. A chave é salva em `~/.config/Guide2Achieve/steam_api_key` (permissão 0600) e enviada à Steam Web API nas requisições que precisam dela. Não compartilhe a chave. Sem chave, a Sala mostra os jogos deste computador. Para trocar ou remover a chave, use **Chave da Steam…** na bandeja.

**Sincronização:** em segundo plano, com no máximo 4 requisições por segundo. A Sala abre na hora com o que já está salvo, atualiza sozinha se a última sincronização tiver mais de 6 h e também tem o botão **Atualizar**. Conquistas obtidas em outro aparelho (ex.: Steam Deck) também entram. Se os *detalhes de jogo* do seu perfil estiverem privados, a Sala avisa como tornar públicos.

**Controle na Sala:** LB/RB trocam a seção, o D-pad move, ▼ confirma, ▶ volta, ◀ ordena, Start inverte a ordem e ▲ alterna o modo ou o filtro. A Sala não pausa jogos nem captura o controle. No teclado, Ctrl+Tab troca a seção.

## Limitações

- As notificações aparecem sobre jogos em **tela cheia sem bordas** ou **em janela**. Em **tela cheia exclusiva**, não aparecem.
- Linux com **X11**. Wayland ainda não é suportado. Windows está planejado.
- Para não ver duas notificações por conquista, desative o aviso de conquistas nas configurações de notificação da Steam.

## Testado com

| Jogo | Plataforma | Data | Resultado |
|---|---|---|---|
| Cookie Clicker (appid 1454400) | Linux Mint/Cinnamon X11, Proton 11.0 | 2026-11-12 | Card de troféu aparece por cima do jogo em tempo real |
| Interface e notificações | Linux Mint 22.3, Cinnamon 6.6.9, X11 | 2026-12-09 | Sala de Troféus, painel, notificações e opções de chave verificados no ambiente do mantenedor |

> Dica (Big Picture): ao abrir pelo Big Picture, o Proton liga o **Xalia** (navegação por controle), que pode deixar jogos em Electron, como o Cookie Clicker, com **tela preta**. Para evitar, use `PROTON_USE_XALIA=0 %command%` nas Opções de inicialização do jogo.

## Privacidade e segurança

- **Somente leitura:** o app nunca altera conquistas nem grava nada na pasta da Steam.
- O app não injeta código nos jogos. A compatibilidade com sistemas anti-cheat específicos não foi verificada; consulte as regras do jogo antes de usá-lo.
- As notificações locais não exigem login adicional nem chave de API. A Sala de Troféus pode usar uma chave da Steam Web API para sincronizar a biblioteca. O app consulta dados públicos de conquistas e baixa ícones e capas de serviços da Steam, com cache local. A biblioteca em cache pode conter identificadores de conta, perfil e progresso; não compartilhe esses arquivos sem revisá-los.
- Links de guias abrem buscas na Steam, no YouTube ou no DuckDuckGo quando solicitados; as buscas incluem o nome do jogo e da conquista.

## Desenvolvimento

```bash
uv sync
QT_QPA_PLATFORM=offscreen uv run pytest
uv run python tools/make_sounds.py   # regenera os sons originais
```

Design: `docs/superpowers/specs/2026-11-11-guide2achieve-design.md`.

## Compatibilidade e versões

A versão 0.x está em desenvolvimento: recursos, opções de configuração e comportamento podem mudar. Ao chegar a 1.0.0, o projeto documentará quais comandos e configurações serão mantidos compatíveis segundo [SemVer](https://semver.org/lang/pt-BR/). Módulos internos de Python não constituem uma API pública estável.

## Contribuição

Correções, ideias e melhorias são bem-vindas. Consulte [CONTRIBUTING.md](CONTRIBUTING.md) para preparar o ambiente, executar os testes e abrir um pull request. Para relatar vulnerabilidades, siga [SECURITY.md](SECURITY.md).

## Licença

O código e os recursos originais são distribuídos sob a [licença MIT](LICENSE). Sons originais são gerados por `tools/make_sounds.py`. Dependências têm licenças próprias. Guide2Achieve é um projeto independente, sem afiliação declarada com a Valve ou a Sony.

Os ícones de troféu são originais, gerados por `tools/make_trophies.py`, e também usam a licença MIT.
