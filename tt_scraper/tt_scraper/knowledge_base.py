"""
Base de connaissances B2B Tunisie Telecom
Basée sur les vraies offres du site https://www.tunisietelecom.tn/entreprise/
"""

from langchain.schema import Document


def get_tt_b2b_knowledge() -> list[Document]:
    """
    Retourne les documents de connaissance pour le RAG
    Basé sur les vraies offres et services de Tunisie Telecom Entreprise
    """

    documents = [
        # === CONNECTIVITÉ FIXE ===
        Document(
            page_content="""
            **Fibre Optique Pro - Tunisie Telecom Entreprise**
            
            La Fibre Optique Pro est la solution très haut débit dédiée aux entreprises.
            
            Caractéristiques :
            - Débit symétrique : jusqu'à 1 Gbps
            - IP fixe incluse
            - SLA (Service Level Agreement) garanti : 99.8% de disponibilité
            - Router professionnel fourni en location
            - Support technique prioritaire 24/7
            
            Tarification :
            - Redevance de raccordement : payable une seule fois (montant selon étude)
            - Redevance mensuelle selon le débit choisi
            - Engagement minimum : 3 ans renouvelable par tacite reconduction
            
            Conditions :
            - Éligibilité technique à vérifier (étude de faisabilité)
            - Zone de couverture fibre à confirmer
            - Délai d'installation : 5-10 jours ouvrables après étude positive
            
            Pour souscrire : Espace Entreprise TT ou appeler le 1298
            """,
            metadata={"category": "connectivité", "service": "fibre_pro", "type": "offre"}
        ),

        Document(
            page_content="""
            **ADSL Pro - Tunisie Telecom Entreprise**
            
            L'ADSL Pro est la solution haut débit pour les entreprises sur réseau cuivre.
            
            Caractéristiques :
            - Débit : jusqu'à 20 Mbps
            - IP fixe incluse
            - SLA garanti : 96% de disponibilité
            - Support technique prioritaire
            
            Tarification :
            - Redevance mensuelle selon le débit
            - Engagement : 1 an renouvelable par tacite reconduction
            
            Avantages :
            - Couverture plus large que la fibre
            - Mise en service rapide
            - Solution économique pour les PME
            
            Pour souscrire : Espace Entreprise TT ou appeler le 1298
            """,
            metadata={"category": "connectivité", "service": "adsl_pro", "type": "offre"}
        ),

        Document(
            page_content="""
            **Box 5G Pro - Tunisie Telecom Entreprise**
            
            La Box 5G Pro est la solution Internet très haut débit sans fil pour les entreprises.
            
            Caractéristiques :
            - Connexion 5G ultra-rapide
            - Installation immédiate sans travaux
            - Partage de connexion Wi-Fi jusqu'à 32 utilisateurs
            - Débit élevé en download et upload
            
            Idéal pour :
            - Entreprises en zone non couverte par la fibre
            - Événements professionnels temporaires
            - Bureaux nomades ou temporaires
            
            Pour souscrire : Espace Entreprise TT ou appeler le 1298
            """,
            metadata={"category": "connectivité", "service": "box_5g_pro", "type": "offre"}
        ),

        Document(
            page_content="""
            **FASTlink - Tunisie Telecom Entreprise**
            
            FASTlink est la solution de connectivité dédiée aux entreprises nécessitant un débit garanti.
            
            Caractéristiques :
            - Liaison point à point dédiée
            - Débit garanti et symétrique
            - Haute disponibilité
            - Sécurité renforcée
            
            Applications :
            - Interconnexion de sites distants
            - Accès aux data centers
            - Connexion aux services cloud
            
            Pour souscrire : Contacter un conseiller B2B au 1298
            """,
            metadata={"category": "connectivité", "service": "fast_link", "type": "offre"}
        ),

        # === MOBILITÉ & ESIM ===
        Document(
            page_content="""
            **eSIM B2B - Tunisie Telecom Entreprise**
            
            L'eSIM B2B est la carte SIM intégrée pour les entreprises.
            
            Avantages :
            - Pas de carte SIM physique à gérer
            - Activation à distance des lignes
            - Gestion simplifiée du parc mobile
            - Idéal pour les flottes d'entreprise
            
            Compatible avec :
            - Smartphones récents supportant l'eSIM
            - Objets connectés (IoT)
            
            Pour activer : Espace client My TT Business ou agence TT
            """,
            metadata={"category": "mobilité", "service": "esim_b2b", "type": "offre"}
        ),

        Document(
            page_content="""
            **ACS (Advanced Communication Services) - Tunisie Telecom**
            
            ACS est la solution de communications unifiées pour les entreprises.
            
            Services inclus :
            - Voix sur IP
            - Messagerie unifiée
            - Visioconférence
            - Collaboration en temps réel
            
            Bénéfices :
            - Réduction des coûts de communication
            - Amélioration de la productivité
            - Flexibilité du travail à distance
            
            Pour souscrire : Contacter un conseiller au 1298
            """,
            metadata={"category": "mobilité", "service": "acs", "type": "offre"}
        ),

        # === CLOUD & SÉCURITÉ ===
        Document(
            page_content="""
            **TT Cloud PBX - Tunisie Telecom Entreprise**
            
            TT Cloud PBX est le standard téléphonique virtuel dans le cloud.
            
            Fonctionnalités :
            - Standard téléphonique virtuel
            - Gestion des appels entrants/sortants
            - Serveur vocal interactif (SVI)
            - Messagerie vocale
            - Transfert d'appels
            - Statistiques d'appels en temps réel
            
            Avantages :
            - Pas d'investissement matériel
            - Mise à jour automatique
            - Évolutivité selon les besoins
            - Accessible de n'importe où
            
            Idéal pour : PME, startups, entreprises avec télétravail
            
            Pour souscrire : Espace Entreprise TT ou appeler le 1298
            """,
            metadata={"category": "cloud", "service": "tt_cloud_pbx", "type": "offre"}
        ),

        Document(
            page_content="""
            **Anti DDoS - Tunisie Telecom Entreprise**
            
            La protection Anti DDoS sécurise la connectivité Internet des entreprises.
            
            Protection contre :
            - Attaques par déni de service distribué (DDoS)
            - Attaques volumétriques
            - Attaques protocolaires
            - Attaques applicatives
            
            Caractéristiques :
            - Surveillance 24/7
            - Mitigation automatique
            - Rapports de sécurité
            - Bande passante protégée
            
            Pour souscrire : Contacter le service sécurité au 1298
            """,
            metadata={"category": "sécurité", "service": "anti_ddos", "type": "offre"}
        ),

        Document(
            page_content="""
            **Smart Lights - Tunisie Telecom Entreprise**
            
            Smart Lights est la solution d'éclairage intelligent connecté.
            
            Fonctionnalités :
            - Contrôle à distance de l'éclairage
            - Programmation horaire
            - Détection de présence
            - Optimisation énergétique
            - Tableau de bord de consommation
            
            Bénéfices :
            - Réduction de la consommation énergétique
            - Amélioration du confort des employés
            - Sécurité renforcée
            
            Pour souscrire : Espace Entreprise TT ou agence commerciale
            """,
            metadata={"category": "iot", "service": "smart_lights", "type": "offre"}
        ),

        # === APPLICATIONS MÉTIER ===
        Document(
            page_content="""
            **Business Tawa - Tunisie Telecom Entreprise**
            
            Business Tawa est la suite d'applications métier pour les entreprises.
            
            Modules disponibles :
            - La Réunion change avec Business Tawa (visioconférence)
            - Le Contrôle change avec Business Tawa (gestion à distance)
            - La Vente change avec Business Tawa (caisse virtuelle, e-commerce)
            
            Fonctionnalités :
            - Visioconférence HD
            - Gestion de projet
            - Collaboration documentaire
            - E-commerce intégré
            - Paiement en ligne
            
            Pour souscrire : Espace Entreprise TT ou appeler le 1298
            """,
            metadata={"category": "applications", "service": "business_tawa", "type": "offre"}
        ),

        Document(
            page_content="""
            **RapidoPro - Tunisie Telecom Entreprise**
            
            RapidoPro est la solution de paiement mobile professionnelle.
            
            Fonctionnalités :
            - Acceptation des paiements par mobile
            - Transferts d'argent professionnels
            - Gestion des encaissements
            - Rapports de transactions
            
            Idéal pour :
            - Commerçants
            - Prestataires de services
            - Livreurs
            - Petites entreprises
            
            Pour souscrire : Application My TT Business ou agence TT
            """,
            metadata={"category": "applications", "service": "rapidopro", "type": "offre"}
        ),

        # === PROCÉDURES & SUPPORT ===
        Document(
            page_content="""
            **Support Technique Pro - Tunisie Telecom**
            
            Numéros d'urgence :
            - 1298 : Support Pro 24/7
            - 1200 : Service client général
            - 1280 : Réclamation
            
            Procédure panne Internet entreprise :
            1. Redémarrer le routeur (débrancher 30 secondes)
            2. Vérifier les câbles (fibre/ADSL et électrique)
            3. Tester avec un autre appareil
            4. Vérifier l'état du réseau sur le site TT
            5. Si problème persiste : appeler le 1298
            
            Ouverture ticket :
            - Par téléphone : 1298
            - En ligne : Espace client My TT Business
            - Par email : support.pro@tunisietelecom.tn
            
            Délai de traitement :
            - Panne critique : 4 heures
            - Panne standard : 24 heures ouvrables
            - Réclamation : 5 jours ouvrables
            """,
            metadata={"category": "support", "type": "procedure"}
        ),

        Document(
            page_content="""
            **Procédure Réclamation Facture - Tunisie Telecom Entreprise**
            
            Étapes :
            1. Vérifier la consommation sur My TT Business
            2. Comparer avec le mois précédent
            3. Si anomalie constatée :
               - Ouvrir un ticket via 1298 ou espace client
               - Fournir le numéro de compte client
               - Décrire l'anomalie
            4. Délai de traitement : 5 jours ouvrables
            5. Si non résolu : escalade au service réclamation (1280)
            
            Modes de paiement :
            - Prélèvement automatique
            - Paiement en ligne (My TT Business)
            - Agence TT
            - TT Cash
            """,
            metadata={"category": "facturation", "type": "procedure"}
        ),

        Document(
            page_content="""
            **Espace Client My TT Business**
            
            My TT Business est l'espace client en ligne pour les entreprises.
            
            Fonctionnalités :
            - Consulter et payer les factures
            - Suivre la consommation
            - Gérer les abonnements
            - Ouvrir des tickets de support
            - Télécharger les attestations
            - Modifier les coordonnées
            
            Accès : https://www.tunisietelecom.tn/entreprise/my-tt-business/
            
            Inscription : Nécessite le numéro de compte client et un email professionnel
            """,
            metadata={"category": "espace_client", "type": "info"}
        ),

        Document(
            page_content="""
            **Résiliation Contrat Entreprise - Tunisie Telecom**
            
            Conditions de résiliation :
            - ADSL Pro : préavis de 1 mois (engagement 1 an)
            - Fibre Pro : préavis de 3 mois (engagement 3 ans)
            - Mobile : préavis selon l'offre souscrite
            
            Procédure :
            1. Envoyer une lettre de résiliation recommandée
            2. Ou demande via l'espace client My TT Business
            3. Régulariser les factures en cours
            4. Retourner le matériel loué (routeur, etc.)
            5. Payer les frais de résiliation anticipée si applicable
            
            Attention : Des pénalités peuvent s'appliquer en cas de résiliation avant la fin de l'engagement.
            """,
            metadata={"category": "contrats", "type": "procedure"}
        ),
    ]

    return documents