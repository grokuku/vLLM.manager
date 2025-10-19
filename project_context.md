#### Date de dernière mise à jour : 2025-10-17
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
    *   **Monitoring Système et Améliorations UX - Statut : IMPLÉMENTÉ**
    *   **Fiabilisation des Statuts et Gestion des Secrets - Statut : IMPLÉMENTÉ**
    *   **Gestion Interactive et Débogage Amélioré - Statut : IMPLÉMENTÉ**
    *   **Gestion des Modèles Locaux - Statut : IMPLÉMENTÉ**
    *   **Support Multi-GPU et Améliorations de l'Interface - Statut : IMPLÉMENTÉ**
    *   **Robustesse Environnementale et `dtype` - Statut : IMPLÉMENTÉ**
    *   **Interface de Test par Chat - Statut : IMPLÉMENTÉ (BLOQUÉ PAR BUG)**
        *   Ajout d'un bouton "Test" sur les serveurs `healthy`.
        *   Création d'une modale de chat déplaçable pour interagir avec le modèle.
        *   Implémentation d'un endpoint API (`/api/servers/{id}/chat`) agissant comme proxy sécurisé vers le serveur vLLM.
    
    ---
    
    ## 5. Plan de Développement / Fonctionnalités Cibles
    
    ### Phase 4 : Robustesse et Finalisation
    *   **Amélioration de la Robustesse :**
        *   Gérer les cas d'erreur où un processus vLLM ne démarre pas correctement et le signaler dans l'UI.
        *   Afficher des notifications de succès ou d'erreur plus claires dans l'interface (par exemple, des "toasts").
    
    ---
    
    ## 6. Problèmes Connus et Investigations
    
    *   **Titre :** Crash des serveurs vLLM au démarrage avec l'image `vllm/vllm-openai:v0.11.0`.
    *   **Statut :** En cours d'investigation.
    *   **Symptôme :** Les processus vLLM crashent immédiatement après avoir été lancés, avant même de pouvoir répondre à un health check.
    *   **Cause Racine Identifiée :** Un bug dans la dépendance `flashinfer` de vLLM. Le code de détection de l'architecture GPU (`check_cuda_arch`) tente d'appeler une méthode de chaîne de caractères (`.isdigit()`) sur une variable de type entier, provoquant une `AttributeError` fatale.
    *   **Tentatives de Résolution (Échouées) :**
        1.  **Mise à jour du pilote NVIDIA Hôte :** A résolu un problème plus grave de "kernel panic" mais n'a pas corrigé l'erreur logicielle dans `flashinfer`.
        2.  **Contournement via Variable d'Environnement :** L'ajout de `VLLM_DISABLE_FLASHINFER=1` dans `docker-compose.yml` et sa propagation via `subprocess` s'est avéré inefficace. L'erreur se produit dans une phase d'initialisation qui semble ignorer cette variable.
    *   **Prochaine Étape Suggérée :** Mettre à jour l'image de base dans le `Dockerfile` vers une version plus récente (ex: `v0.12.2`) qui a de fortes chances d'avoir corrigé ce bug dans sa dépendance `flashinfer`.