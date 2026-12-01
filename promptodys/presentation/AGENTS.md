# Couche présentation : le panneau de contrôle

- [control_panel.py](control_panel.py) : vue Tk (`ControlPanel` : widgets, dialogues), sans tests automatisés.
- [panel_controller.py](panel_controller.py) : logique du panneau (`PanelController`), Protocols `PanelView` et `EditorWindow`.
- [editor_state.py](editor_state.py) : `EditorState`, état de l'éditeur suivi par le panneau.

## Threads

- L'état de l'interface (dont `EditorState`) ne se modifie que sur le thread de l'interface. Les autres threads (Eel, lancement de l'éditeur, sauvegarde, traitement IA) passent par `PanelController._in_ui_thread()` ; ils peuvent seulement attendre (`Event.wait`).
- Contre la fin tardive d'une opération remplacée : un jeton par opération (jeton de lancement de l'éditeur, `threading.Event` d'annulation du traitement IA).
- Pas de verrou, et pas d'argument « affectation atomique grâce au GIL » : l'atomicité ne règle pas l'ordre des écritures. Quand c'est simple, l'objet vérifie lui-même le thread et lève `RuntimeError`.

## Logique testable sans Tk

- `panel_controller.py` et `editor_state.py` n'importent ni `tkinter` ni `sv_ttk` (contrat import-linter) : c'est là que va toute logique à tester. `ControlPanel` ne fait qu'afficher et transmettre les clics.
- La présentation n'importe pas l'infrastructure, ni `eel`, `google`, `reportlab`.

## Câblage vue / contrôleur

- `main()` ([app.py](../app.py)) est le seul endroit qui câble : il crée `ControlPanel`, puis `PanelController(view=panel, ...)`, puis appelle `panel.set_controller(controller)`.
- `set_controller()` ne fait que stocker la référence. `run()` lève `RuntimeError` si aucun contrôleur n'a été donné.
- Chaque bouton et `WM_DELETE_WINDOW` appellent une méthode privée de la vue (`_on_open_editor`, `_on_closing`...), jamais une `lambda` ni `command=self._controller.xxx` (lu trop tôt : `_build()` précède `set_controller()`).
- La vue ne reçoit pas de dépendances qu'elle ne ferait que transmettre, et ne relaie pas les signaux de React (Eel appelle directement `controller.on_editor_open/close`).
