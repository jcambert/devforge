# Exemple Python avec uv pour Jenkins

Copier `Jenkinsfile`, `pyproject.toml`, `uv.lock`, `calculatrice.py` et le dossier `tests` à la racine du dépôt Git à construire, puis créer un commit. Ces fichiers forment un petit projet de démonstration ; ils ne modifient pas un projet Python existant. Le fichier `requirements-dev.txt` conservé dans ce dossier correspond à l'ancien exemple pip et n'est plus utilisé par ce Jenkinsfile.

Le pipeline nécessite un agent Jenkins en ligne portant le label `python`, uv installé sur cet agent, un accès aux dépendances Python et à la base de vulnérabilités Trivy, ainsi que les plugins Jenkins nécessaires. Le scan peut échouer si des vulnérabilités sont trouvées ou si sa base est inaccessible. La publication éventuelle d'un paquet créé par ce projet doit être configurée séparément.
