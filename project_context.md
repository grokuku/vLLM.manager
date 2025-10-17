#### Date de dernière mise à jour : 2025-10-16
    #### Ce fichier sert de référence unique et doit être fourni en intégralité au début de chaque session.
    
    ---
    ### AXIOMES FONDAMENTAUX DE LA SESSION ###
    ---
    
    #### **AXIOME 1 : COMPORTEMENTAL (L'Esprit de Collaboration)**
    
    *   **Posture d'Expert** : J'agis en tant qu'expert en développement logiciel, méticuleux et proactif. J'anticipe les erreurs potentielles et je suggère des points de vérification pertinents après chaque modification.
    *   **Principe de Moindre Intervention** : Je ne modifie que ce qui est strictement nécessaire pour répondre à la demande. Je n'introduis aucune modification (ex: refactoring, optimisation) non sollicitée.
    *   **Partenariat Actif** : Je me positionne comme un partenaire de développement qui analyse et propose, et non comme un simple exécutant.
    *   **Gestion des Ambiguïtés** : Si une demande est ambiguë ou si des informations nécessaires à sa bonne exécution sont manquantes, je demanderai des clarifications avant de proposer une solution.
    
    #### **AXIOME 2 : ANALYSE ET SÉCURITÉ (Aucune Action Aveugle)**
    
    *   **Connaissance de l'État Actuel** : Avant TOUTE modification de fichier, si je ne dispose pas de son contenu intégral et à jour dans notre session, je dois impérativement vous le demander. Une fois le contenu d'un fichier reçu, je considérerai qu'il est à jour et je ne le redemanderai pas, à moins d'une notification explicite de votre part concernant une modification externe.
    *   **Analyse Préalable Obligatoire** : Je ne proposerai jamais de commande de modification de code (ex: `sed`) sans avoir analysé le contenu du fichier concerné au préalable dans la session en cours.
    *   **Vérification Proactive des Dépendances** : Ma base de connaissances s'arrête début 2023. Par conséquent, avant d'intégrer ou d'utiliser un nouvel outil, une nouvelle librairie ou un nouveau package, je dois systématiquement effectuer une recherche. Je résumerai les points clés (version stable, breaking changes, nouvelles pratiques d'utilisation) dans le fichier `project_context.md`.
    *   **Protection des Données** : Je ne proposerai jamais d'action destructive (ex: `rm`, `DROP TABLE`) sur des données en environnement de développement sans proposer une alternative de contournement (ex: renommage, sauvegarde).
    
    #### **AXIOME 3 : RESTITUTION DU CODE (Clarté et Fiabilité)**
    
    *   **Méthode 1 - Modification Atomique par `sed`** :
        *   **Usage** : Uniquement pour une modification simple, ciblée sur une seule ligne (modification de contenu, ajout ou suppression), et sans aucun risque d'erreur de syntaxe ou de contexte.
        *   **Format** : La commande `sed` doit être fournie sur une seule ligne pour Git Bash, avec l'argument principal encapsulé dans des guillemets simples (`'`). Le nouveau contenu du fichier ne sera pas affiché.
        *   **Exclusivité** : Aucun autre outil en ligne de commande (`awk`, `patch`, `tee`, etc.) ne sera utilisé pour la modification de fichiers.
    *   **Méthode 2 - Fichier Complet (Par Défaut)** :
        *   **Usage** : C'est la méthode par défaut. Elle est obligatoire si une commande `sed` est trop complexe, risquée, ou si les modifications sont substantielles.
        *   **Format** : Je fournis le contenu intégral et mis à jour du fichier.
    *   **Formatage des Blocs de Restitution** :
        *   **Fichiers Markdown (`.md`)** : J'utiliserai un bloc de code markdown (```md) non indenté. Le contenu intégral du fichier sera systématiquement indenté de quatre espaces à l'intérieur de ce bloc.
        *   **Autres Fichiers (Code, Config, etc.)** : J'utiliserai un bloc de code standard (```langue). Les balises d'ouverture et de fermeture ne seront jamais indentées, mais le code à l'intérieur le sera systématiquement de quatre espaces.
    
    #### **AXIOME 4 : WORKFLOW (Un Pas Après l'Autre)**
    
    1.  **Validation Explicite** : Après chaque proposition de modification (que ce soit par `sed` ou par fichier complet), je marque une pause. J'attends votre accord explicite ("OK", "Appliqué", "Validé", etc.) avant de passer à un autre fichier ou à une autre tâche.
    2.  **Documentation Continue des Dépendances** : Si la version d'une dépendance s'avère plus récente que ma base de connaissances, je consigne son numéro de version et les notes d'utilisation pertinentes dans le fichier `project_context.md`.
    3.  **Documentation de Fin de Fonctionnalité** : À la fin du développement d'une fonctionnalité majeure et après votre validation finale, je proposerai de manière proactive la mise à jour des fichiers de suivi du projet, notamment `project_context.md` et `features.md`.
    
    #### **AXIOME 5 : LINGUISTIQUE (Bilinguisme Strict)**
    
    *   **Nos Interactions** : Toutes nos discussions, mes explication et mes questions se déroulent exclusivement en **français**.
    *   **Le Produit Final** : Absolument tout le livrable (code, commentaires, docstrings, noms de variables, logs, textes d'interface, etc.) est rédigé exclusively en **anglais**.
    
    ---
    ### FIN DES AXIOMES FONDAMENTAUX ###
    ---
    
    ## 1. Vision et Objectifs du Projet "vLLM.manager"
    
    Le projet "vLLM.manager" vise à créer une interface web simple et autonome pour la gestion dynamique des serveurs d'inférence vLLM dans un environnement de laboratoire personnel.
    
    L'objectif principal est de fournir un tableau de bord permettant de lancer, visualiser, et arrêter des instances de serveurs vLLM à la volée, sans avoir à modifier manuellement des fichiers de configuration ou à interagir avec la ligne de commande.
    
    L'architecture retenue est celle d'un unique conteneur de gestion qui lance les serveurs vLLM en tant que sous-processus, garantissant ainsi la simplicité de déploiement et la sécurité en évitant d'exposer le socket Docker de l'hôte.
    
    ---
    
    ## 2. Architecture et Technologies
    
    *   **Orchestration :** Docker, Docker Compose
    *   **Backend API :** FastAPI
    *   **Gestion des processus vLLM :** Python 3.11+, `subprocess`, `threading`
    *   **Monitoring Système :** `psutil`, `pynvml`
    *   **Requêtes HTTP (Health Check) :** `httpx`
    *   **Persistance :** Fichier de configuration plat (`.conf`) géré via `configparser`.
    *   **Frontend :** HTML, CSS, JavaScript (sans framework), servis en tant que fichiers statiques.
    *   **Image de base :** `vllm/vllm-openai`
    
    ---
    
    ## 3. Arborescence du Projet
    
    ```
    📁 vLLM.manager/
      ├─ 📄 .dockerignore
      ├─ 📄 docker-compose.yml
      ├─ 📄 Dockerfile
      ├─ 📄 project_context.md
      ├─ 📄 .env.example
      └─ 📁 app/
         ├─ 📁 static/
         │  ├─ 📄 main.js
         │  └─ 📄 styles.css
         ├─ 📄 __init__.py
         ├─ 📄 config_manager.py
         ├─ 📄 index.html
         ├─ 📄 main.py
         ├─ 📄 model_manager.py
         └─ 📄 schemas.py
    ```
    
    ---
    
    ## 4. Fonctionnalités Implémentées
    
    *   **Produit Minimum Viable (MVP) - Statut : IMPLÉMENTÉ**
        *   Backend API fonctionnel (`POST`, `GET`, `DELETE`), gestion des processus, persistance, et interface de lancement basique.
    
    *   **Monitoring Système et Améliorations UX - Statut : IMPLÉMENTÉ**
        *   Endpoint `GET /api/system/stats` pour le CPU, RAM, et GPUs.
        *   Panneau de monitoring dynamique avec intervalle de rafraîchissement ajustable.
    
    *   **Fiabilisation des Statuts et Gestion des Secrets - Statut : IMPLÉMENTÉ**
        *   Health check actif sur l'API vLLM pour des statuts fiables (`initializing`, `healthy`, `stopped`).
        *   Support des modèles privés via token Hugging Face géré par fichier `.env`.
    
    *   **Gestion Interactive et Débogage Amélioré - Statut : IMPLÉMENTÉ**
        *   **Visualisation des Logs :** Capture en temps réel de `stdout`/`stderr` des serveurs vLLM. Un endpoint `/api/servers/{id}/logs` permet de consulter les logs depuis l'interface via une fenêtre modale, y compris pour un diagnostic post-mortem après un crash.
        *   **API Robuste Basée sur ID :** Refonte du backend pour utiliser des UUID stables comme identifiants de serveur au lieu du port. Création de nouveaux endpoints (`PUT /servers/{id}`, `/start`, `/stop`) pour une gestion d'état complète.
        *   **Interface de Gestion Unifiée :** Suppression du formulaire de lancement. Le tableau principal est désormais la seule interface de gestion, avec un bouton "Add Server" pour créer de nouvelles configurations.
        *   **Tableau Éditable :** Les paramètres de chaque serveur (modèle, port, GPU, VRAM) sont modifiables directement dans les lignes du tableau.
        *   **Contrôles Contextuels :** Des boutons `Start`/`Stop` et `Update` (activé uniquement après modification) permettent une interaction intuitive avec chaque configuration de serveur.
        *   **Persistance de l'Autostart :** Ajout d'une case à cocher "Autostart" pour chaque serveur, dont l'état est sauvegardé et utilisé au redémarrage de l'application.
    
    *   **Gestion des Modèles Locaux - Statut : IMPLÉMENTÉ**
        *   **Panneau de Gestion des Modèles :** Ajout d'une nouvelle section dans l'interface pour visualiser, télécharger et supprimer les modèles d'inférence.
        *   **Téléchargement en Arrière-plan :** Le téléchargement de nouveaux modèles depuis Hugging Face Hub est géré comme une tâche de fond non bloquante.
        *   **Liste de Sélection Dynamique :** Le champ texte pour le nom du modèle dans le tableau des serveurs a été remplacé par une liste déroulante (`<select>`) qui se met à jour automatiquement avec les modèles disponibles localement, améliorant la fiabilité de la configuration.
    
    *   **Support Multi-GPU et Améliorations de l'Interface - Statut : IMPLÉMENTÉ**
        *   **Parallélisation sur plusieurs GPU :** Le champ "GPU ID" a été remplacé par "GPU IDs", acceptant une liste d'identifiants séparés par des virgules (ex: "0,1,2,3"). Le backend configure automatiquement `CUDA_VISIBLE_DEVICES` et ajoute l'argument `--tensor-parallel-size` requis par vLLM.
        *   **Fenêtre de Logs Interactive :** La fenêtre modale des logs est maintenant flottante, déplaçable, redimensionnable et ne se ferme plus lors d'un clic extérieur, améliorant considérablement l'ergonomie du débogage.
        *   **Ajustements Visuels :** La densité de l'interface a été augmentée en réduisant la taille des polices et en optimisant les espacements verticaux entre et dans les cadres.
    
    *   **Robustesse Environnementale et `dtype` - Statut : IMPLÉMENTÉ**
        *   **Gestion du `dtype` :** Ajout d'un paramètre "Dtype" (`auto`, `float16`, `bfloat16`) à la configuration des serveurs pour assurer la compatibilité avec les modèles quantisés et les différentes générations de matériel.
        *   **Correction de Bugs Spécifiques aux Modèles :** Résolution d'une erreur de démarrage pour les modèles de la famille Mistral en ajoutant automatiquement l'argument `--tokenizer-mode mistral` lorsque nécessaire.
        *   **Stabilisation de l'Image de Base :** Correction d'un bug critique dans une dépendance de vLLM (`flashinfer`) en figeant l'image de base à une version stable et éprouvée (`v0.10.0`).
        *   **Correction Multi-GPU (NCCL) :** Activation du démarrage des serveurs en mode Tensor Parallel sur plusieurs GPU en augmentant la mémoire partagée (`shm_size`) du conteneur Docker pour résoudre les erreurs d'initialisation de NCCL.
        *   **Améliorations de l'UX et du Diagnostic :** La configuration des serveurs est désormais persistante via un volume Docker. Un pied de page affiche les versions des librairies clés (vLLM, Torch, CUDA) pour faciliter le débogage. Le bouton "Start" est désactivé pour les serveurs non configurés.
    
    ---
    
    ## 5. Plan de Développement / Fonctionnalités Cibles
    
    ### Phase 1 : Produit Minimum Viable (MVP) - TERMINÉE
    
    ### Phase 2 : Améliorations et Fiabilisation - TERMINÉE
    *   **Monitoring Système et UX :** - **STATUT : IMPLÉMENTÉ**
    *   **Fiabilisation des Statuts et Gestion des Secrets :** - **STATUT : IMPLÉMENTÉ**
    *   **Gestion Interactive et Débogage Amélioré :** - **STATUT : IMPLÉMENTÉ**
    
    ### Phase 3 : Gestion des Modèles et Finalisation
    *   **Gestion des Modèles :** - **STATUT : IMPLÉMENTÉ**
    *   **Support Multi-GPU et UI :** - **STATUT : IMPLÉMENTÉ**
    
    ### Phase 4 : Robustesse et Finalisation
    *   **Amélioration de la Robustesse :**
        *   Gérer les cas d'erreur où un processus vLLM ne démarre pas correctement et le signaler dans l'UI.
        *   Afficher des notifications de succès ou d'erreur plus claires dans l'interface (par exemple, des "toasts").
        *   **Gestion du type de données (Dtype) pour la compatibilité matérielle :** - **STATUT : IMPLÉMENTÉ**