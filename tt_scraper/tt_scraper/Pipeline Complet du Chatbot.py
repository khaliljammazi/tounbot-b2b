"""
Chatbot B2B Tunisie Telecom - Compréhension dialecte tunisien
"""

import sys
import os
import re
from typing import Optional

# Ajouter le dossier courant au path pour importer le package tounbot
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tounbot.dialect_processor import TunisianDialectProcessor  # ← ABSOLU
from tounbot.rag_system import get_rag_system, SimpleRAG         # ← ABSOLU
from tounbot.config import TT_NUMBERS                            # ← ABSOLU


class TounBotB2B:
    """
    Chatbot B2B Tunisie Telecom - Compréhension dialecte tunisien
    """

    def __init__(self, use_rag: bool = True):
        self.dialect_processor = TunisianDialectProcessor()
        self.conversation_history = []
        self.session_context = {}

        # Initialiser le RAG (ou fallback)
        try:
            if use_rag:
                self.qa_system = get_rag_system()
            else:
                self.qa_system = SimpleRAG()
        except Exception:
            self.qa_system = SimpleRAG()

    def process_message(self, user_message: str) -> dict:
        """Traite un message utilisateur et retourne la réponse structurée"""

        # 1. Détection de la langue/script
        script = self.dialect_processor.detect_script(user_message)
        normalized = self.dialect_processor.normalize(user_message)

        # 2. Extraction des entités B2B
        entities = self.dialect_processor.extract_entities_b2b(normalized)

        # 3. Classification de l'intention
        intent = self._classify_intent(normalized)

        # 4. Détection d'urgence
        urgency = self._detect_urgency(normalized, intent)

        # 5. Mise à jour du contexte de session
        self._update_context(entities, intent)

        # 6. Génération de la réponse
        response = self._generate_response(user_message, normalized, intent, urgency, entities)

        # 7. Construction de la réponse structurée
        result = {
            "response": response,
            "intent": intent,
            "entities": entities,
            "urgency": urgency,
            "script_detected": script,
            "suggested_actions": self._suggest_actions(intent, urgency, entities),
            "escalation_needed": urgency == "critique" or intent == "contact_humain",
            "session_context": self.session_context.copy()
        }

        # Sauvegarder dans l'historique
        self.conversation_history.append({
            "user": user_message,
            "bot": response,
            "metadata": result
        })

        return result

    def _classify_intent(self, text: str) -> str:
        """Classifie l'intention du message"""
        text_lower = text.lower()

        intents = {
            "panne_internet": [
                'قطع', 'ma yemchich', 'panne', 'مش يمشي', 'ماشي', 'coupé',
                'marche pas', 'ma yemchich chay', 'ma famesh', 'ما فماش',
                'ma yekhdemch', 'ما يخدمش', 'déconnecté', 'déconnexion'
            ],
            "lenteur_connexion": [
                'بطيء', 'bathi', 'lent', 'lenteur', 'slow', 'ma yekfi',
                'تقطع', 'ta9ta3', 'coupure', 'instable', 'ma yemchich bien'
            ],
            "demande_devis": [
                'ثمن', 'prix', 'tarif', 'devis', 'chhal', 'combien', 'شحال',
                'بش ناخو', 'besh nekhou', 'souscrire', 'abonnement', 'pack',
                'offre', 'forfait', 'pack', 'tarification', 'coût'
            ],
            "litige_facture": [
                'فاتورة', 'fatura', 'facture', 'غالية', 'ghalia', 'cher',
                'montant', 'payer', 'paiement', 'impayé', 'relevé', 'consommation'
            ],
            "resiliation": [
                'فسخ', 'résilier', 'resiliation', 'نفسخ', 'nefsakh',
                'résilier', 'résiliation', 'annuler', 'résilier contrat'
            ],
            "ouvrir_ticket": [
                'ticket', 'طيكي', 'tikit', 'réclamation', 'شكوى',
                'reclamation', 'plainte', 'problème', 'mochkel', 'مشكل'
            ],
            "contact_humain": [
                'عون', 'aoun', 'agent', 'humain', 'technicien', 'taknik',
                'conseiller', 'conseiller', 'personne', 'quelqu\'un', 'appeler'
            ],
            "modifier_offre": [
                'بدل', 'baddel', 'changer', 'modifier', 'nzid', 'نزيد',
                'augmenter', 'diminuer', 'changement', 'mise à niveau', 'upgrade'
            ],
            "demande_facture": [
                'فاتورة', 'fatura', 'facture', 'الفاتورة', 'relevé',
                'consommation', 'détail facture'
            ],
            "info_service": [
                'fibre', 'adsl', 'cloud', 'pbx', '5g', 'box', 'tawa',
                'rapidopro', 'smart lights', 'anti ddos', 'esim', 'acs'
            ],
            "espace_client": [
                'my tt', 'espace client', 'connexion', 'mot de passe',
                'login', 'compte', 'identifier'
            ],
        }

        for intent, keywords in intents.items():
            if any(kw in text_lower for kw in keywords):
                return intent

        return "information_generale"

    def _detect_urgency(self, text: str, intent: str) -> str:
        """Détecte le niveau d'urgence"""
        text_lower = text.lower()

        urgent_keywords = [
            'urgent', 'ضروري', 'darouri', 'critique', 'critique',
            'deadline', 'موعد', 'ma3ad', 'wakt', 'وقت', 'haja', 'حاجة',
            'maintenant', 'الآن', 'fouri', 'فوري', 'rapidement', 'vite'
        ]

        critical_keywords = [
            'ma yemchich chay', 'قطع كل', 'total', 'aucune connexion',
            'pas d\'internet', 'pas de connexion', 'tout est coupé'
        ]

        # Panne avec mots critiques
        if any(kw in text_lower for kw in critical_keywords):
            return "critique"

        # Panne internet avec urgence
        if intent in ["panne_internet", "coupure", "lenteur_connexion"]:
            if any(kw in text_lower for kw in urgent_keywords):
                return "critique"
            return "haute"

        # Facture impayée critique
        if intent == "litige_facture" and any(kw in text_lower for kw in ['impayé', 'couper', 'suspendu']):
            return "haute"

        return "normale"

    def _update_context(self, entities: list, intent: str):
        """Met à jour le contexte de la session"""
        for entity in entities:
            if entity['type'] == 'service':
                self.session_context['last_service'] = entity['value']
            if entity['type'] == 'type_entreprise':
                self.session_context['type_entreprise'] = entity['value']
            if entity['type'] == 'numero_ligne':
                self.session_context['numero_ligne'] = entity['value']

        self.session_context['last_intent'] = intent

    def _generate_response(self, original_msg: str, normalized: str, intent: str, urgency: str, entities: list) -> str:
        """Génère la réponse selon l'intention et l'urgence"""

        if urgency == "critique":
            return self._handle_urgency(entities)

        if intent == "panne_internet":
            return self._handle_panne_internet(normalized, entities)

        if intent == "lenteur_connexion":
            return self._handle_lenteur(normalized, entities)

        if intent in ["demande_devis", "comparer_offres"]:
            return self._handle_pricing(normalized, entities)

        if intent == "litige_facture":
            return self._handle_facture_litige(normalized, entities)

        if intent == "resiliation":
            return self._handle_resiliation(normalized, entities)

        if intent == "info_service":
            return self._handle_service_info(normalized, entities)

        if intent == "espace_client":
            return self._handle_espace_client(normalized, entities)

        # Fallback RAG
        rag_response = self.qa_system.run(original_msg)
        return rag_response["result"]

    def _handle_urgency(self, entities: list) -> str:
        """Gère les cas urgents"""
        numero = next((e['value'] for e in entities if e['type'] == 'numero_ligne'), 'non précisé')

        return f"""
🚨 **Panne critique détectée**

Voici les étapes immédiates :
1. **Redémarrez votre routeur** (débranchez 30 secondes)
2. **Vérifiez les câbles** (fibre/ADSL et électrique)
3. **Testez avec un autre appareil**

Si le problème persiste :
📞 **Appelez immédiatement le {TT_NUMBERS['support_pro']}** (Support Pro 24/7)
ou
🎫 **J'ouvre un ticket prioritaire pour vous**

Numéro de ligne concerné : {numero}
"""

    def _handle_panne_internet(self, text: str, entities: list) -> str:
        """Gère les pannes Internet"""
        services = [e['value'] for e in entities if e['type'] == 'service']

        response = """
🔧 **Diagnostic Panne Internet**

Essayez ces étapes dans l'ordre :

**Étape 1 :** Redémarrer le routeur (débrancher 30s)
**Étape 2 :** Vérifier les câbles (fibre/ADSL et électrique)
**Étape 3 :** Tester avec un autre appareil ou câble
**Étape 4 :** Vérifier les voyants du routeur

Si le problème persiste après ces étapes :
📞 **Appeler le 1298** (Support Pro 24/7)
ou
🎫 **Ouvrir un ticket** via My TT Business

"""

        if 'fibre_pro' in services:
            response += "\n💡 *Vous êtes abonné Fibre Pro. Le SLA garantit une intervention sous 4h en cas de panne critique.*"

        return response

    def _handle_lenteur(self, text: str, entities: list) -> str:
        """Gère les problèmes de lenteur"""
        return """
🐌 **Problème de lenteur**

Voici les vérifications à faire :

1. **Testez votre débit** sur speedtest.tn
2. **Vérifiez le nombre d'utilisateurs** connectés simultanément
3. **Redémarrez le routeur** pour vider le cache
4. **Vérifiez les mises à jour** du firmware du routeur

Si le débit testé est inférieur à 50% du débit souscrit :
📞 **Appeler le 1298** ou
🎫 **Ouvrir un ticket** via My TT Business

Nos techniciens vérifieront la qualité de votre ligne.
"""

    def _handle_pricing(self, text: str, entities: list) -> str:
        """Gère les demandes de tarifs/devis"""
        services = [e['value'] for e in entities if e['type'] == 'service']
        type_ent = next((e['value'] for e in entities if e['type'] == 'type_entreprise'), None)

        # Si un service spécifique est mentionné
        if services:
            service = services[0]
            rag_response = self.qa_system.run(f"tarif {service} entreprise")
            return rag_response["result"]

        # Demande générale de devis
        response = """
📋 **Demande de devis Tunisie Telecom Entreprise**

باش نعطيك الdevis الصحيح، نحتاج نعرف :

• **نوع الشركة** : PME / Grande Entreprise / Startup
• **عدد الموظفين** : Combien d'employés ?
• **الاستعمال** : Bureautique, cloud, visioconférence, e-commerce...
• **العنوان** : Pour vérifier la disponibilité fibre
• **الخدمات المطلوبة** : Internet fixe, mobile, cloud, sécurité...

**Services disponibles :**
- 🔵 Fibre Pro (débit jusqu'à 1 Gbps)
- 🔵 ADSL Pro (jusqu'à 20 Mbps)
- 🔵 Box 5G Pro (sans fil, immédiat)
- 🔵 TT Cloud PBX (standard virtuel)
- 🔵 Business Tawa (applications métier)
- 🔵 Anti DDoS (sécurité)

📞 **Ou préférez-vous qu'un conseiller vous rappelle ?**
Appeler le **1298** ou laisser vos coordonnées.
"""

        if type_ent:
            response += f"\n\n✅ *Type d'entreprise détecté : {type_ent}*"

        return response

    def _handle_facture_litige(self, text: str, entities: list) -> str:
        """Gère les litiges de facturation"""
        return """
📄 **Litige Facture - Procédure**

**Étape 1 :** Vérifier votre consommation sur **My TT Business**
**Étape 2 :** Comparer avec le mois précédent
**Étape 3 :** Si anomalie confirmée :

→ Ouvrir un ticket via :
   • 📞 **1298** (Support Pro)
   • 💻 **My TT Business** en ligne
   • 📧 support.pro@tunisietelecom.tn

**Infos à fournir :**
- Numéro de compte client
- Numéro de facture
- Description de l'anomalie

**Délai de traitement :** 5 jours ouvrables

**Modes de paiement :**
- Prélèvement automatique
- Paiement en ligne (My TT Business)
- Agence TT / TT Cash
"""

    def _handle_resiliation(self, text: str, entities: list) -> str:
        """Gère les demandes de résiliation"""
        return """
📝 **Résiliation Contrat Entreprise**

**Conditions selon le service :**

| Service | Engagement | Préavis |
|---------|-----------|---------|
| ADSL Pro | 1 an | 1 mois |
| Fibre Pro | 3 ans | 3 mois |
| Mobile | Selon offre | Selon contrat |

**Procédure :**
1. Envoyer une **lettre de résiliation recommandée**
2. Ou demande via **My TT Business**
3. Régulariser les factures en cours
4. Retourner le matériel loué (routeur, etc.)

⚠️ **Attention :** Des pénalités peuvent s'appliquer en cas de résiliation anticipée avant la fin de l'engagement.

Pour plus d'infos : **1298** ou agence commerciale TT
"""

    def _handle_service_info(self, text: str, entities: list) -> str:
        """Gère les demandes d'info sur un service spécifique"""
        services = [e['value'] for e in entities if e['type'] == 'service']

        if services:
            service = services[0]
            rag_response = self.qa_system.run(f"informations {service} tunisie telecom entreprise")
            return rag_response["result"]

        return """
📋 **Services B2B Tunisie Telecom**

**Connectivité Fixe :**
- 🔵 Fibre Pro (débit jusqu'à 1 Gbps)
- 🔵 ADSL Pro (jusqu'à 20 Mbps)
- 🔵 Box 5G Pro (sans fil)
- 🔵 FASTlink (liaison dédiée)

**Mobilité :**
- 📱 eSIM B2B
- 📱 ACS (Communications unifiées)

**Cloud & Sécurité :**
- ☁️ TT Cloud PBX (standard virtuel)
- 🛡️ Anti DDoS
- 💡 Smart Lights

**Applications Métier :**
- 📊 Business Tawa (visio, gestion, vente)
- 💳 RapidoPro (paiement mobile)

Quel service vous intéresse ? Je peux vous donner plus de détails !
"""

    def _handle_espace_client(self, text: str, entities: list) -> str:
        """Gère les questions sur l'espace client"""
        return """
🔐 **My TT Business - Espace Client Entreprise**

**Accès :** https://www.tunisietelecom.tn/entreprise/my-tt-business/

**Fonctionnalités :**
- Consulter et payer les factures
- Suivre la consommation
- Gérer les abonnements
- Ouvrir des tickets de support
- Télécharger les attestations
- Modifier les coordonnées

**Inscription :**
- Numéro de compte client requis
- Email professionnel
- Création de mot de passe sécurisé

**Problème de connexion ?**
📞 Appeler le **1298** ou visiter une agence TT
"""

    def _suggest_actions(self, intent: str, urgency: str, entities: list) -> list:
        """Suggère des actions suivantes"""
        actions = []

        if urgency == "critique":
            actions.append({"action": "appeler_1298", "label": f"📞 Appeler {TT_NUMBERS['support_pro']}"})
            actions.append({"action": "ticket_urgent", "label": "🎫 Ticket Urgent"})

        if intent == "demande_devis":
            actions.append({"action": "simulation", "label": "🧮 Simulation en ligne"})
            actions.append({"action": "rdv_conseiller", "label": "📅 RDV Conseiller"})

        if intent in ["panne_internet", "lenteur_connexion"]:
            actions.append({"action": "diagnostic", "label": "🔧 Diagnostic en ligne"})
            actions.append({"action": "ticket", "label": "🎫 Ouvrir un ticket"})

        if intent == "litige_facture":
            actions.append({"action": "consulter_facture", "label": "📄 Voir ma facture"})
            actions.append({"action": "ticket_reclamation", "label": "🎫 Réclamation"})

        if intent == "info_service":
            actions.append({"action": "plus_details", "label": "ℹ️ Plus de détails"})
            actions.append({"action": "devis_service", "label": "💰 Demander un devis"})

        actions.append({"action": "agent_humain", "label": "👤 Parler à un agent"})

        return actions

    def get_history(self) -> list:
        """Retourne l'historique de la conversation"""
        return self.conversation_history

    def reset_session(self):
        """Réinitialise la session"""
        self.conversation_history = []
        self.session_context = {}