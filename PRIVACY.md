# Privacy notice / Aviso de privacidade

This notice describes Guide2Achieve, including its experimental Windows support. It covers the application, not the independent practices of Steam, GitHub or other services. The project is under development; revisit this notice when updating.

## Data used and why

- **Local Steam data:** the application reads the current account identifier, profile name and game achievement files to detect unlocks and display progress. For the Platinum scene it also reads the game's playtime (`localconfig.vdf`) and Steam's log of game processes (`gameprocess_log.txt`), to tell the hours played and how many times the game was opened; neither is stored or sent. It does not modify Steam files.
- **Optional Steam Web API key:** if you provide a key, it is saved on your computer and sent to Steam in API requests. The app requests your Steam ID, profile name and avatar, owned games, playtime and achievement progress to populate the Trophy Room. Steam's privacy settings affect what is returned. The key is not needed for unlock notifications.
- **Friends page (needs the key):** only while that page is open, the app requests your Steam friends list and, for each friend, name, avatar, online status, current game, games of the last 2 weeks and achievements in them, as far as their Steam privacy settings allow. The status is read again every minute. This stays in memory and is discarded when the app closes; avatars go to a temporary folder removed on exit. Covers and icons of the games shown stay in the image cache. Real names and locations that Steam may include in the answer are ignored. Nothing is sent to anyone but Steam.
- **Compare page (needs the key):** when you choose a friend or type a profile, the app requests that person's name, avatar, games and achievements from Steam, as far as their privacy settings allow, and only while the page is open. This stays in memory and is discarded when the app closes, with avatars in a temporary folder. Covers, achievement icons and global percentages of the games read stay in the cache; they do not say whose games they are.
- **Public Steam data:** the app requests achievement percentages, icons, game covers and, when available, your avatar from Steam or its content delivery providers. These requests can reveal your IP address and the resources requested to those providers.
- **Updates:** supported non-development installations periodically contact GitHub to check a release or branch, and download an update if you choose to install it. GitHub can receive your IP address and request details. Package installation can also contact the relevant package and Python distribution services.
- **Guide searches:** when you choose a guide or search link, your browser opens Steam Community, YouTube or DuckDuckGo with the game and/or achievement in the URL. Those services handle the request under their own policies.

The application code has no analytics or reporting endpoint that sends your library to the Guide2Achieve project. This statement concerns the application, not what third-party services receive through network requests or what you choose to share in reports.

## Local storage and deletion

Settings, the API key and the achievement counts you keep by hand (`manual_progress.json`, game and achievement IDs with a number) are stored in the application's configuration directory. Cached images, percentages and a per-account SQLite library database may contain your Steam ID, profile and achievement history. Data remains until replaced or manually removed; there is no automatic deletion schedule for the library cache. The rarity cache's freshness interval is not a deletion schedule. A size-limited log in the cache directory (`guide2achieve.log`) records achievement names, game IDs and errors, which may include local file paths; it is never sent anywhere. `seen_unlocks.json`, also in the cache directory, keeps the time of the last unlock you saw in each game, to mark new ones, and `seen_platinums.json` keeps the IDs of the games whose Platinum was already shown.

To remove the stored key, use **Steam key… → Remove key**. This does not revoke the key at Steam and does not delete cached library data. To revoke it, use Steam's API key page.

To remove the saved key, your manual achievement counts and the cache for all accounts, choose **Remove local data…** in the tray and confirm. The app quits; the deletion happens before the app opens its cache on its next start. Settings remain, the Steam key is not revoked at Steam, and local Steam files and third-party data are not deleted. The app reports a deletion error and retries on the next start if removal fails. Starting the app again can recreate local data.

Alternatively, first quit Guide2Achieve. In your file manager, remove only its `Guide2Achieve` configuration and cache folders, **not** the Steam folder. Default locations are shown below; Qt standard paths may differ if your system or environment is configured differently:

| System | Configuration and key | Cache and library database |
|---|---|---|
| Linux | `~/.config/Guide2Achieve` | `~/.cache/Guide2Achieve` |
| Windows | `%LOCALAPPDATA%\Guide2Achieve` | `%LOCALAPPDATA%\cache\Guide2Achieve` |

Removing these folders also resets settings and can remove data for every account used in the app. Restarting with Steam or a key available can recreate local data. Files retained in backups or by third-party services are not removed by this action. Uninstalling the application alone may leave these folders behind.

The key is stored as plaintext. On Linux, the app requests owner-only file permissions; on Windows, Python's permission mode does not establish equivalent ACL restrictions, so access depends on Windows permissions inherited by the file. Protect your computer account and do not share the key, configuration folder, logs or cache.

Steam's [Web API terms](https://steamcommunity.com/dev/apiterms) describe an API key as personal and prohibit sharing it with third parties. Whether entering your own key in an independently developed local application is compatible with those terms requires clarification from Valve; do not provide a key if you are uncomfortable with that uncertainty. See also [Valve's privacy policy](https://store.steampowered.com/privacy_agreement/).

## Privacy contact

For privacy questions or requests concerning this project, contact [thales.salata@gmail.com](mailto:thales.salata@gmail.com). Please do not send API keys, passwords or unnecessary personal information. This contact does not control data retained by Steam, GitHub or other third parties.

## Português

O aplicativo lê arquivos locais da Steam para detectar conquistas. Se você fornecer uma chave opcional da Steam Web API, ela fica salva no computador e é enviada à Steam nas consultas de perfil, jogos e conquistas. Percentuais e imagens podem ser buscados da Steam e de seus provedores mesmo sem chave. A verificação de atualizações consulta o GitHub; ao abrir guias, o navegador envia os termos ao serviço escolhido. Esses serviços podem receber seu endereço IP e dados da requisição.

A página **Amigos** precisa da chave e, só enquanto está aberta, pede à Steam a sua lista de amigos e, de cada um, nome, foto, se está online, o jogo atual, os jogos das últimas 2 semanas e as conquistas neles, conforme a privacidade de cada perfil. O status é consultado de novo a cada minuto. Esses dados ficam só na memória e são descartados quando o app fecha; as fotos vão para uma pasta temporária, apagada ao sair. As capas e os ícones dos jogos mostrados ficam no cache de imagens. Nome real e localização que a Steam possa incluir na resposta são ignorados.

A página **Comparar** também precisa da chave: quando você escolhe um amigo ou digita um perfil, o app pede à Steam o nome, a foto, os jogos e as conquistas dessa pessoa, conforme a privacidade dela e só com a página aberta. Isso fica só na memória e é descartado ao fechar o app, com as fotos numa pasta temporária. Capas, ícones e percentuais globais dos jogos lidos ficam no cache, sem dizer de quem são.

As configurações, a chave, imagens e um banco local com dados de perfil e progresso podem permanecer no computador. Um log de tamanho limitado na pasta de cache (`guide2achieve.log`) registra nomes de conquistas, IDs de jogos e erros, que podem incluir caminhos de arquivos locais; ele nunca é enviado. O arquivo `seen_unlocks.json`, também no cache, guarda a hora da última conquista vista em cada jogo, para marcar as novas, e `seen_platinums.json` guarda os IDs dos jogos cuja Platina já foi mostrada. **Remover chave** apaga a chave local, mas não a revoga na Steam nem apaga o cache. Em **Remover dados locais…**, você pode fechar o aplicativo e agendar a remoção da chave e de todo o cache de todas as contas para antes da próxima abertura; as configurações são mantidas. A Steam, seus arquivos e dados de terceiros não são apagados. Se a remoção falhar, o aplicativo avisa e tenta novamente na próxima abertura. Os dados locais podem ser recriados ao iniciar.

Também é possível fechar o aplicativo e remover somente as pastas `Guide2Achieve` de configuração e cache mostradas na tabela acima; isso redefine as configurações. Não apague a pasta da Steam. Backups e dados de terceiros não são apagados por essas ações.

A chave fica em texto simples. No Linux o aplicativo solicita permissões restritas ao dono; no Windows a proteção depende das permissões herdadas do sistema, e `chmod(0600)` não garante uma ACL equivalente. Não compartilhe a chave, logs ou pastas locais.

Os [termos da Steam Web API](https://steamcommunity.com/dev/apiterms) descrevem a chave como pessoal e proíbem seu compartilhamento com terceiros. A compatibilidade de inserir sua própria chave em um aplicativo local independente precisa ser esclarecida com a Valve; não forneça a chave se não estiver confortável com essa incerteza. Veja também a [política de privacidade da Valve](https://store.steampowered.com/privacy_agreement/).

O código do aplicativo não possui um serviço de telemetria que envie a biblioteca ao projeto Guide2Achieve. Isso não descreve as práticas da Steam, do GitHub ou dos outros serviços acessados. O aviso será atualizado conforme o aplicativo evoluir.

Para dúvidas ou solicitações de privacidade relacionadas ao projeto, escreva para [thales.salata@gmail.com](mailto:thales.salata@gmail.com). Não envie chaves de API, senhas ou dados pessoais desnecessários. Esse contato não controla os dados mantidos pela Steam, pelo GitHub ou por outros terceiros.
