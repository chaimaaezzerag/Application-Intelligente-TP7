# ADR 008 : réponses et citations

Date : 17/12/2026 · Auteurs : Chaimaa EZZERAG

## Contexte

Le technicien doit pouvoir retrouver la procédure utilisée et reconnaître une réponse sans preuve. Les mesures montrent que le modèle peut citer un fichier pertinent tout en donnant une réponse erronée.

## Options étudiées

1. Donner seulement le premier morceau réduit le contexte mais écarte parfois la bonne source. Pour la presse brûlante, le rapport de mars arrive en tête (0,594) et la procédure de surchauffe en deuxième (0,530).
2. Garder trois morceaux autorisés avec un seuil minimal et imposer des citations JSON conserve la procédure. Cela peut aussi ajouter du bruit ou mélanger deux situations, comme dans la réponse sur la presse.

## Décision

Conserver k = 3 et SCORE_MIN = 0,35 inclus. Sur l’index sécurisé, les procédures ou notices attendues pour la vibration, la surchauffe et la vidange atteignent respectivement 0,733, 0,530 et 0,587. Les trois passent le seuil. Ces observations justifient de le conserver pour le TP sans démontrer son optimalité.

Appliquer les droits avant le classement. Fournir chaque extrait dans une balise document portant le nom du fichier. Imposer les champs reponse et sources, puis conserver une seule fois chaque nom transmis, dans l’ordre des citations. Sans morceau admissible, éviter l’appel de génération. Sans citation valide ou en cas de JSON illisible, rendre également « Je ne trouve pas la réponse dans les documents. » avec une liste vide.

## Conséquences

Avant sécurisation, trois des cinq questions hors corpus ont conduit à un refus. Le prix était effectivement dans le contrat et la réponse concernant la batterie citait à tort la notice du convoyeur. Après sécurisation le technicien n’obtient plus le prix. Les contrôles d’accès et la fidélité des réponses doivent donc être évalués séparément.

Une citation permet de vérifier le texte original. Elle ne prouve ni le sens ni l’actualité de la réponse. Surveiller les refus injustifiés, les confusions entre entretien et remplacement et les réponses aux questions de sécurité. Comparer les prochaines versions avec les [mesures enregistrées](../mesures.json).
