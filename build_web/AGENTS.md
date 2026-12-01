# build_web : bundle généré de l'éditeur React

- Ne jamais éditer ces fichiers à la main : ils viennent de `npm run build` dans le dépôt voisin `../promptoDYS_editor` (branche principale `main`).
- Reconstruire : `npm run build` dans `../promptoDYS_editor`, vider `build_web/static/` (sinon les anciens bundles s'accumulent et partent dans l'exe), copier `build/.` dans `build_web/`, puis vérifier que `index.html` référence le nouveau `main.<hash>.js`. L'utilisateur commite dans les deux dépôts ; ici, un commit à part (« fix(editor): Rebuild the editor bundle so that… »). Ce fichier est hors de `static/` : la copie le laisse en place.
- Un changement de l'éditeur demande une branche du même nom dans les deux dépôts, créée par l'utilisateur.
- Vérifier qu'Eel trouve une fonction exposée par React : `eel.init('build_web'); eel._js_functions`.
- En cas de doute sur la fraîcheur du bundle, comparer les empreintes des fichiers `main.<hash>.js` avec le build de l'éditeur.
- Les source maps (`.map`) restent ici pour déboguer mais ne sont pas embarquées : `PromptoDYS.spec` liste explicitement ce qu'il prend dans `build_web/` (ce fichier n'en fait pas partie).
- `config.yaml` (mode développeur) n'est lu qu'au premier lancement : ensuite, la valeur stockée dans le localStorage de Chrome prime.
- Procédure complète : [doc/ARCHITECTURE.md](../doc/ARCHITECTURE.md), section 6.
