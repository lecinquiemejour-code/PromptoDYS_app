# Paquet promptodys : conventions communes

Vaut pour tout le code du paquet. Les règles propres à chaque couche sont dans `domain/`, `infrastructure/` et `presentation/`. Détail et exemples : [CONTRIBUTING.md](../CONTRIBUTING.md), « Standards de code » et « Logs ».

## Couches

- `domain/` ← `infrastructure/` et `presentation/` ; `presentation` n'importe pas `infrastructure`, ni l'inverse. Contrats import-linter dans [pyproject.toml](../pyproject.toml) (`uv run lint-imports`).
- [app.py](app.py) est la seule racine d'assemblage, hors des couches : `main()` crée les adaptateurs, la vue et le contrôleur et les câble ; `run_processing()` assemble le traitement IA. Aucune couche ne l'importe.
- `askGeminiPrompto.py` (racine) n'est qu'une enveloppe de `main()`, gardée pour `PromptoDYS.spec` et la doc.

## Code

- Noms (modules, classes, fonctions, attributs) en anglais ; messages, docstrings et commentaires en français. Un commentaire dit pourquoi, pas quoi.
- Importer le module, pas ses fonctions : `from promptodys.domain import note`, puis `note.extract_note_content(...)` (un test peut alors le remplacer par `monkeypatch.setattr(note, ...)`).
- Ce qui ne sert qu'au module est préfixé `_` ; une regex compilée s'appelle `_XXX_PATTERN`.
- Ligne de 120 caractères maximum ; ruff (`F, E, W, B, UP, SIM, T20`) et pyright `standard` doivent passer.

## Logs

- `_logger = logging.getLogger(__name__)`, jamais `print()`. Le code ne choisit pas la destination : `infrastructure/logs.configure()` s'en charge.
- Le niveau d'abord, l'émoji ensuite :
  - `error` ❌ : l'opération n'a pas abouti, ou une donnée de l'élève est perdue ;
  - `warning` ⚠️ : résultat dégradé ou à vérifier, rien de perdu ;
  - `info` avec tout autre émoji (✅, 📖, 💾...) : déroulement normal, y compris annulations et refus déjà expliqués par une popup ;
  - `debug` 🔍 : détails de diagnostic.
- Pas de `critical`. Erreur rattrapée de cause imprévue : `_logger.error("❌ ...", exc_info=True)`.
- Pas de `\n` de mise en page dans un message : marquer avec `extra=log_marks.SECTION` (ouvre une partie) ou `extra=log_marks.FRAGMENT` (morceau d'un texte reçu par bouts).
