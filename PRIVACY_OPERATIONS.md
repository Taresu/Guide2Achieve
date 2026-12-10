# Privacy operations

This is a practical procedure for the project maintainer, not a legal determination that every obligation is satisfied. Contact: [thales.salata@gmail.com](mailto:thales.salata@gmail.com).

## Data inventory

| Operation | Data | Purpose | Location / recipient | Retention |
|---|---|---|---|---|
| Read Steam files | Account ID, profile name, game and achievement progress | Detect and show achievements | Steam files on the user's device | Managed by Steam and the user |
| Optional Steam Web API | API key, Steam ID, profile, games and achievements | Populate Trophy Room | Steam API; application cache on user's device | Until refreshed or locally removed; Steam's policy also applies |
| Public content | Game ID, image paths and connection metadata | Show percentages and artwork | Steam and content delivery providers; local cache | Cache retained until removed; providers' policies apply |
| Update check | Version or branch requested, connection metadata | Find an update | GitHub; update state in local settings | Local settings until removed; GitHub's policy applies |
| Guide search | Game and achievement terms, connection metadata | Open a user-selected search | Steam Community, YouTube or DuckDuckGo via browser | Governed by the selected service |
| Privacy/support correspondence | Information the person sends | Respond to requests | Maintainer's email provider | Review and delete when no longer needed, subject to applicable obligations |

The maintainer does not operate a central library database in the current application. The user's device, backups and third-party services may be in different countries. This inventory must be revised when features or services change.

## Requests from data subjects

1. Receive requests at the privacy contact. Do not ask for a Steam password or API key. Request only the minimum information needed to understand and, when appropriate, verify a request.
2. Record the request and applicable deadline securely. Identify whether the project actually holds the requested information, for example in correspondence, or whether it exists only on the user's device or at a third party.
3. Explain what can be done, provide local removal instructions where applicable, and refer the person to Steam, GitHub or another service for data controlled by that service. Do not promise to delete data the project cannot access.
4. Respond within applicable legal and regulatory deadlines; document the response and securely dispose of request records when no longer needed, subject to applicable obligations. Escalate uncertain identity, legal basis or disputed requests for legal review.

## Security incidents

1. Contain the incident, preserve necessary evidence and avoid collecting extra secrets. If a Steam key may be exposed, advise its owner to revoke or replace it through Steam.
2. Record when the incident became known, the affected data and people, likely consequences, containment and recovery actions. Assess promptly whether it can cause relevant risk or harm and whether the project is the responsible controller for the affected processing.
3. If notification is required, follow the [ANPD incident communication procedure](https://www.gov.br/anpd/pt-br/canais_atendimento/agente-de-tratamento/comunicado-de-incidente-de-seguranca-cis) and applicable deadlines, including any legally available differentiated deadlines. Notify affected people when required. Seek legal help if uncertain.

