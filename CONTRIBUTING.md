# Como contribuir

Obrigado por ajudar a melhorar o Guide2Achieve! Para mudanças grandes, abra uma issue para discutir a proposta antes de implementá-la.

## Preparação

No Linux com X11, instale Python 3.13 ou superior, [uv](https://docs.astral.sh/uv/) e a Steam. Clone o repositório usando o endereço do botão **Code** no GitHub, entre na pasta e execute:

```bash
uv sync
uv run guide2achieve
```

## Desenvolvimento e testes

Crie uma branch para a mudança. Mantenha a lógica de conquistas em `core/`, a integração com Steam em `steam/` ou `services/` e a interface em `ui/`. Siga o estilo Python existente e inclua testes para alterações de comportamento.

```bash
QT_QPA_PLATFORM=offscreen uv run pytest
QT_QPA_PLATFORM=offscreen uv run pytest tests/core/test_detector.py
```

Alguns testes de entrada usam `pynput` e ainda precisam de acesso a uma sessão X11, mesmo com Qt em modo offscreen.

Use dados sintéticos e as fixtures de `tests/conftest.py`; nunca envie arquivos reais da Steam, chaves, tokens, configurações pessoais ou logs com dados privados. A interface é em português brasileiro.

## Commits e pull requests

Faça commits atômicos: cada commit deve representar uma alteração coerente e revisável. Use mensagens curtas no padrão observado no projeto, como `fix: corrige ordenação` ou `feat: adiciona filtro`. Descreva o problema e a solução no pull request, informe como testou, vincule a issue quando houver e inclua capturas para mudanças visuais. Não inclua informações pessoais nas capturas.

As versões seguem [SemVer 2.0.0](https://semver.org/lang/pt-BR/). Enquanto a versão for `0.y.z`, a API pública ainda pode mudar; descreva incompatibilidades nas notas de lançamento. Após `1.0.0`, aumente MAJOR para incompatibilidades, MINOR para funcionalidades compatíveis e PATCH para correções compatíveis. Uma versão já lançada não deve ser alterada.

## Licença e recursos

Ao contribuir, envie apenas conteúdo que você tem direito de compartilhar sob a licença aplicável. O código e os ícones originais do projeto usam MIT.

Para relatar problemas de segurança, use o procedimento privado em [SECURITY.md](SECURITY.md).
