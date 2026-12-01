# PromptoDYS_app : consignes pour l'agent

Application Python (panneau Tkinter, serveur Eel, Gemini) qui corrige les notes d'élèves DYS et produit un rapport PDF. L'éditeur React est dans le dépôt voisin `../promptoDYS_editor` (branche principale `main`, ici `master`), son bundle est copié dans `build_web/`. Architecture : [doc/ARCHITECTURE.md](doc/ARCHITECTURE.md) ; règles de code, logs et tests : [CONTRIBUTING.md](CONTRIBUTING.md).

Ce fichier vaut pour tout le dépôt. Chaque dossier ci-dessous a son `AGENTS.md`, chargé quand un de ses fichiers est lu :

| Fichier | Portée |
|---|---|
| [promptodys/AGENTS.md](promptodys/AGENTS.md) | Conventions communes au paquet : noms, imports, logs, couches, `app.py` |
| [promptodys/domain/AGENTS.md](promptodys/domain/AGENTS.md) | Domaine pur, ports, pyright strict |
| [promptodys/infrastructure/AGENTS.md](promptodys/infrastructure/AGENTS.md) | Adaptateurs, Eel, Gemini, config, choix assumés |
| [promptodys/presentation/AGENTS.md](promptodys/presentation/AGENTS.md) | Panneau : thread de l'interface, câblage vue/contrôleur |
| [tests/AGENTS.md](tests/AGENTS.md) | Règles des tests |
| [build_web/AGENTS.md](build_web/AGENTS.md) | Bundle généré de l'éditeur |

## Façon de travailler

- Un sujet (bug, refactor, doc) par branche. Avant la première modification d'un fichier du dépôt, proposer un nom de branche (`fix/...`, `feat/...`, `refactor/...`, `docs/...`, `build/...`, `chore/...`) et attendre que l'utilisateur l'ait créée : il crée et nomme la branche lui-même. Un plan approuvé ne remplace pas cette étape.
- Configuration de l'agent de dev (`AGENTS.md`, `.claude/`...) : branche `chore/ai-agent-<sujet>`, commits `chore(ai-agent): <Description in English>`. Les autres commits suivent Conventional Commits (CONTRIBUTING.md, « Structure des commits »), en anglais.
- Expliquer la solution et en discuter avant d'écrire le code : l'utilisateur challenge souvent le design (qui porte l'état, noms, duplication).
- Un bug voisin repéré en chemin se signale, il ne se corrige pas dans la même branche.
- Ne jamais lancer `git add` ni `git commit`, ni les mentionner dans un plan : l'utilisateur teste, commite et fusionne lui-même.
- Ne pas modifier à la main `uv.lock` ni la version dans `pyproject.toml` (voir CONTRIBUTING.md, « Quelle commande uv utiliser ? » et « Publier une version »).
- Ne jamais lire `GeminiKey.txt` (clé API réelle).
- Mettre à jour la doc touchée par un changement : README.md, CONTRIBUTING.md, doc/*.md (dont les statuts de doc/REVUE_PROJET.md et doc/RECOMMANDATIONS.md), et la section `[Non publié]` de CHANGELOG.md si le changement est notable. Une correction de bug testable vient avec un test (checklist PR de CONTRIBUTING.md).

## Commandes

```bash
uv sync --locked                 # environnement exact de uv.lock
uv run ruff check                # lint (la CI lance les quatre vérifications suivantes)
uv run ruff format --check       # formatage
uv run lint-imports              # contrats entre couches (pyproject.toml)
uv run pyright                   # types
uv run pytest                    # tests, sans réseau ni écran
uv run python -m promptodys      # lancer l'application
```

- Sur ce poste, toute commande uv qui touche le réseau (`uv sync`, `uv lock`, `uv version`) demande `--system-certs` (sinon `UnknownIssuer`). `--offline` ne suffit pas : le cache est incomplet.
- CI (`.github/workflows/ci.yml`) : vérifications sous Linux, tests et build PyInstaller sous Windows. `gh` n'est pas installé : l'état des runs se lit sans authentification par `curl -s "https://api.github.com/repos/lecinquiemejour-code/PromptoDYS_app/actions/runs?branch=<branche>"` puis `/actions/runs/<id>/jobs`. Les journaux renvoient 403 : demander à l'utilisateur de coller la partie utile.

## Règles critiques (détail dans les sous-dossiers)

- Dépendances : `presentation → domain ← infrastructure` ; aucune couche n'importe `promptodys/app.py`.
- Aucun `print()` : `_logger = logging.getLogger(__name__)`, niveau puis émoji.
- Aucun test ne crée de fenêtre Tk ; pas de `pytest.skip` défensif.
- L'état de l'interface ne se modifie que sur le thread de l'interface (`PanelController._in_ui_thread()`), avec un jeton contre les fins tardives, jamais de verrou.
- `build_web/` est généré : ne pas l'éditer.

## Pièges connus

- Ne créer ni `CLAUDE.md` ni `CLAUDE.local.md` (y compris par `/init`) : leur présence fait ignorer ces `AGENTS.md` par Claude Code.
