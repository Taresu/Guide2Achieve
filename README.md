# Guide2Achieve

Troféus estilo PlayStation para as conquistas da Steam, mostrados **por cima do jogo**, na hora em que você desbloqueia uma conquista.

- Card de troféu com **Bronze / Prata / Ouro**, calculado pela raridade global, faixa de raridade (Ultra raro, Muito raro, Raro, Comum) e porcentagem.
- **Momento Platina** quando você completa 100% de um jogo.
- **Sons próprios**, que podem ser silenciados.
- Detecção em tempo real **sem login e sem chave de API**: o app lê os arquivos que a própria Steam grava no seu computador.

> Status: v0.1, núcleo e notificação. Em breve: painel do jogo atual, coleção (Sala de Troféus) e Windows.

## Como rodar (Linux)

Requer [uv](https://docs.astral.sh/uv/) e a Steam instalada, com login feito.

```bash
uv sync
uv run guide2achieve
```

O app fica no ícone da bandeja. Pelo menu dá para ligar e desligar as notificações e o som, testar a notificação e a Platina, e ativar "Iniciar com o sistema".

## Limitações

- As notificações aparecem sobre jogos em **tela cheia sem bordas** ou **em janela**. Em **tela cheia exclusiva**, não aparecem.
- Linux com **X11**. Wayland ainda não é suportado. Windows está planejado.
- Para não ver duas notificações por conquista, desative o aviso de conquistas nas configurações de notificação da Steam.

## Testado com

| Jogo | Plataforma | Data | Resultado |
|---|---|---|---|
| Cookie Clicker (appid 1454400) | Linux Mint/Cinnamon X11, Proton 11.0 | 2026-11-12 | Card de troféu aparece por cima do jogo em tempo real |

> Dica (Big Picture): ao abrir pelo Big Picture, o Proton liga o **Xalia** (navegação por controle), que pode deixar jogos em Electron, como o Cookie Clicker, com **tela preta**. Para evitar, use `PROTON_USE_XALIA=0 %command%` nas Opções de inicialização do jogo.

## Privacidade e segurança

- **Somente leitura:** o app nunca altera conquistas nem grava nada na pasta da Steam.
- Não injeta código no jogo, então não há risco com anti-cheat.
- Não exige login nem chave de API. As únicas chamadas externas são a porcentagem global pública das conquistas (Steam Web API) e os ícones da CDN da Steam, ambas em cache local.

## Desenvolvimento

```bash
uv sync
QT_QPA_PLATFORM=offscreen uv run pytest
uv run python tools/make_sounds.py   # regenera os sons originais
```

Design: `docs/superpowers/specs/2026-11-11-guide2achieve-design.md`.

## Licença

MIT. Sons originais gerados por `tools/make_sounds.py`. Sem marcas ou assets da Sony/PlayStation.
