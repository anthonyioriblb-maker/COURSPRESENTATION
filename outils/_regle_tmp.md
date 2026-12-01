### Règle n°0 bis — Contrôle complet après TOUTE modification d'un cours (déc. 2026, demande expresse)
Après n'importe quelle modification d'un `cours.html` ou d'une présentation, même minime, et **avant de rendre la main** :
1. Relire et appliquer **toutes** les règles de ce fichier (règles communes, MathsIORI, COURSPRESENTATION 1 à 11, erreurs fréquentes, « jamais faire ») sur **tout le chapitre** (cours ET présentation), pas seulement la partie demandée. Des défauts déjà présents dans l'ancienne version doivent être repérés et corrigés, pas recopiés.
2. Lancer l'audit automatique : `python3 COURSPRESENTATION/outils/audit_cours.py "<cours.html>" "<présentation.html>"` et corriger chaque point signalé (ou justifier une exception, ex. énoncé affiché d'un coup → classe `step enonce`).
3. Relecture visuelle : capture de chaque slide avec toutes les étapes affichées + PDF du cours, pour repérer ce que l'audit ne voit pas (retours à la ligne dans les calculs, tableau qui déborde, titre collé à la ligne précédente, image qui ne correspond pas au texte).
4. Points oubliés le 01/12/2026 (chapitre 6 4e) à vérifier systématiquement :
   - une puce = une étape (jamais une liste entière dans un seul step) ;
   - une égalité par ligne et par étape (pas de « A = B = C » sur une ligne, pas de calcul coupé en plein milieu par le retour à la ligne) ;
   - jamais de cadre gris (`calcul-detail`) ni d'autre cadre à l'intérieur d'un cadre vert / bleu ;
   - une slide par partie (h2), sans slide « suite » ni « fin » ;
   - chaque image correspond bien au texte qui l'annonce (images décalées d'un cran constatées) ;
   - tableau à compléter : vide dans l'énoncé, puis rempli case par case au clic dans la correction.
Ce contrôle fait partie de la tâche : ne pas attendre que l'enseignant le demande.
