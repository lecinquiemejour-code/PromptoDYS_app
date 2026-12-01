# Tests

pytest, dossiers calqués sur les couches (`domain/`, `infrastructure/`, `presentation/`). Ce que couvre chaque fichier : [CONTRIBUTING.md](../CONTRIBUTING.md), section « Tests ».

## Interdits

- Aucun test ne crée `tk.Tk()` ni `ControlPanel` : sur la CI Windows, plusieurs Tk dans un même processus échouent au hasard (fichiers Tcl de sv_ttk introuvables au 2e Tk), sans reproduction possible sur macOS. La coordination du panneau se teste par `PanelController` et `EditorState` avec une vue simulée ; si une logique est coincée dans la vue, la sortir dans une classe sans Tk.
- Pas de `pytest.skip` « par précaution » (pas d'écran, `TclError`...) : une erreur d'environnement doit faire échouer le test. Un tel skip a déjà masqué une vraie erreur et bloqué la CI des heures.
- Ne jamais remplacer `os._exit` : sous Windows, pytest-timeout s'en sert pour tuer un test bloqué (timeout de 10 s par test, `pyproject.toml`).

## Règles

- Sans Internet ni écran : Gemini, Eel, l'éditeur et Chrome sont simulés ; seuls les tests du port d'Eel ouvrent des sockets sur `localhost`. Le disque seulement dans `tmp_path`, en redirigeant les chemins de `config` par `monkeypatch.setattr(config, ...)`.
- Les faux n'héritent pas des ports : une méthode manquante y lève `AttributeError` dès son appel. Les faux partagés du domaine sont dans [domain/conftest.py](domain/conftest.py).
- Seuls les tests d'un module importent directement ses fonctions ; ailleurs, importer le module et utiliser `monkeypatch.setattr(module, ...)`.
- `test_import.py` vérifie qu'importer une couche, `askGeminiPrompto.py` ou `promptodys.app` ne crée ni dossier ni fenêtre : garder les imports sans effet de bord.
- Des runs CI verts ne prouvent pas qu'un échec intermittent est corrigé.
