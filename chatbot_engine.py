"""
Moteur du chatbot TounBot B2B - Utilise MySQL comme base de connaissances RAG
"""

import re
import json
import hashlib
import secrets
import time
import threading
from datetime import datetime
from typing import Optional, List, Dict

from database import db_manager
from dialect_processor import TunisianDialectProcessor
from rag_system import get_rag_system
from config import TT_NUMBERS


class TounBotEngine:
    """Moteur du chatbot B2B Tunisie Telecom"""

    def __init__(self):
        self.dialect_processor = TunisianDialectProcessor()
        self.session_contexts = {}
        self.qa_system = None
        self._request_state = threading.local()
        self._init_qa_system()

    def _init_qa_system(self):
        """Initialise le systeme RAG (avance ou fallback MySQL)."""
        try:
            self.qa_system = get_rag_system()
        except Exception as e:
            print(f"[Chatbot] RAG non disponible : {e}")
            self.qa_system = None

    def reload_qa_system(self):
        """Recharge le moteur RAG apres une mise a jour des donnees."""
        self.qa_system = None
        self._init_qa_system()

    def process_message(self, user_message: str, user_id: int = None, session_id: str = None) -> dict:
        """Traite un message utilisateur et retourne la reponse"""
        started_at = time.perf_counter()
        self._request_state.sources = []
        history = list(reversed(db_manager.get_conversation_history(session_id, 6))) if session_id else []

        # 1. Detection de la langue/script
        script = self.dialect_processor.detect_script(user_message)
        normalized = self.dialect_processor.normalize(user_message)

        # 2. Extraction des entites B2B
        entities = self.dialect_processor.extract_entities_b2b(normalized)

        # 3. Classification de l'intention depuis MySQL
        intent = self._classify_intent_from_db(normalized)

        # 4. Detection d'urgence
        urgency = self._detect_urgency(normalized, intent)

        # 5. Mise a jour du contexte
        session_context = self._update_context(session_id, entities, intent)

        # 6. Generation de la reponse avec RAG MySQL
        response = self._generate_response(user_message, normalized, intent, urgency, entities, history)
        response_time_ms = round((time.perf_counter() - started_at) * 1000)
        sources = self._request_state.sources

        # 7. Actions suggerees
        suggested_actions = self._suggest_actions(intent, urgency, entities)

        # 8. Sauvegarder dans MySQL si session existe
        if session_id:
            db_manager.save_conversation(
                user_id=user_id,
                session_id=session_id,
                user_message=user_message,
                bot_response=response,
                intent=intent,
                entities=entities,
                urgency=urgency,
                language=script,
                actions=suggested_actions,
                escalation=(urgency == 'critique' or intent == 'contact_humain'),
                sources=sources,
                response_time_ms=response_time_ms
            )

        return {
            "response": response,
            "intent": intent,
            "entities": entities,
            "urgency": urgency,
            "script_detected": script,
            "suggested_actions": suggested_actions,
            "escalation_needed": urgency == "critique" or intent == "contact_humain",
            "sources": sources,
            "response_time_ms": response_time_ms,
            "session_context": session_context.copy()
        }

    def _classify_intent_from_db(self, text: str) -> str:
        """Classifie l'intention en utilisant les mots-cles de la base MySQL"""
        text_lower = text.lower()

        # Recuperer tous les mots-cles depuis MySQL
        keywords = db_manager.get_all_intent_keywords()

        # Compter les occurrences par intention
        intent_scores = {}
        for kw in keywords:
            if kw['keyword'].lower() in text_lower:
                intent_name = kw['intent_name']
                weight = float(kw['weight'])
                intent_scores[intent_name] = intent_scores.get(intent_name, 0) + weight

        # Retourner l'intention avec le plus haut score
        if intent_scores:
            return max(intent_scores, key=intent_scores.get)

        return "information_generale"

    def _detect_urgency(self, text: str, intent: str) -> str:
        """Detecte le niveau d'urgence"""
        text_lower = text.lower()

        critical_keywords = [
            "ma yemchich chay", "قطع كل", "total", "aucune connexion",
            "pas d'internet", "pas de connexion", "tout est coupe"
        ]

        urgent_keywords = [
            "urgent", "ضروري", "darouri", "critique",
            "deadline", "موعد", "ma3ad", "wakt", "وقت", "haja", "حاجة",
            "maintenant", "الآن", "fouri", "فوري", "rapidement", "vite"
        ]

        if any(kw in text_lower for kw in critical_keywords):
            return "critique"

        if intent in ["panne_internet", "coupure", "lenteur_connexion"]:
            if any(kw in text_lower for kw in urgent_keywords):
                return "critique"
            return "haute"

        if intent == "litige_facture" and any(kw in text_lower for kw in ['impaye', 'couper', 'suspendu']):
            return "haute"

        return "normale"

    def _update_context(self, session_id: str, entities: list, intent: str):
        """Met a jour le contexte de la session"""
        context_key = session_id or "anonymous"
        context = self.session_contexts.setdefault(context_key, {})
        for entity in entities:
            if entity['type'] == 'service':
                context['last_service'] = entity['value']
            if entity['type'] == 'type_entreprise':
                context['type_entreprise'] = entity['value']
            if entity['type'] == 'numero_ligne':
                context['numero_ligne'] = entity['value']

        context['last_intent'] = intent
        return context

    def _generate_response(self, original_msg: str, normalized: str, intent: str, urgency: str, entities: list, history=None) -> str:
        """Genere la reponse selon l'intention et l'urgence"""

        if urgency == "critique":
            return self._handle_urgency(entities)

        # Les demandes commerciales et informatives passent par le LLM
        # lorsqu'un fournisseur generatif est configure. Les procedures
        # critiques restent deterministes pour la securite du support.
        if (
            self.qa_system
            and getattr(self.qa_system, "provider", None)
            and intent in {
                "information_generale", "info_service",
                "demande_devis", "comparer_offres"
            }
        ):
            result = self.qa_system.run(original_msg, history=history)
            if result and result.get("result"):
                self._request_state.sources = result.get("source_documents", [])
                return result["result"]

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

        if intent == "contact_humain":
            return self._handle_contact_humain()

        if intent == "ouvrir_ticket":
            return self._handle_ticket()

        # Fallback RAG avec recherche dans MySQL
        return self._rag_fallback(original_msg)

    def _handle_urgency(self, entities: list) -> str:
        """Gere les cas urgents"""
        numero = next((e['value'] for e in entities if e['type']=='numero_ligne'), 'non precise')
        return f"""
🚨 **Panne critique detectee**

Voici les etapes immediates :
1. **Redemarrez votre routeur** (debranchez 30 secondes)
2. **Verifiez les cables** (fibre/ADSL et electrique)
3. **Testez avec un autre appareil**

Si le probleme persiste :
📞 **Appelez immediatement le {TT_NUMBERS['support_pro']}** (Support Pro 24/7)

Numero de ligne concerne : {numero}
"""

    def _handle_panne_internet(self, text: str, entities: list) -> str:
        """Gere les pannes Internet"""
        services = [e['value'] for e in entities if e['type'] == 'service']

        response = """
🔧 **Diagnostic Panne Internet**

Essayez ces etapes dans l'ordre :

**Etape 1 :** Redemarrer le routeur (debrancher 30s)
**Etape 2 :** Verifier les cables (fibre/ADSL et electrique)
**Etape 3 :** Tester avec un autre appareil ou cable
**Etape 4 :** Verifier les voyants du routeur

Si le probleme persiste apres ces etapes :
📞 **Appeler le 1298** (Support Pro 24/7)
ou
🎫 **Ouvrir un ticket** via My TT Business
"""
        if 'fibre_pro' in services:
            response += "\n💡 *Vous etes abonne Fibre Pro. Le SLA garantit une intervention sous 4h en cas de panne critique.*"

        return response

    def _handle_lenteur(self, text: str, entities: list) -> str:
        """Gere les problemes de lenteur"""
        return """
🐌 **Probleme de lenteur**

Voici les verifications a faire :

1. **Testez votre debit** sur speedtest.tn
2. **Verifiez le nombre d'utilisateurs** connectes simultanement
3. **Redemarrez le routeur** pour vider le cache
4. **Verifiez les mises a jour** du firmware du routeur

Si le debit teste est inferieur a 50% du debit souscrit :
📞 **Appeler le 1298** ou
🎫 **Ouvrir un ticket** via My TT Business

Nos techniciens verifieront la qualite de votre ligne.
"""

    def _handle_pricing(self, text: str, entities: list) -> str:
        """Gere les demandes de tarifs/devis"""
        services = [e['value'] for e in entities if e['type'] == 'service']
        type_ent = next((e['value'] for e in entities if e['type'] == 'type_entreprise'), None)

        # Si un service specifique est mentionne, chercher dans MySQL
        if services:
            service = services[0]
            kb_result = db_manager.search_knowledge(service.replace('_', ' '))
            if kb_result:
                offer = kb_result[0]
                return f"""
📋 **{offer['title']}**

{offer['description'][:300]}...

**Avantages :**
{offer['advantages'][:400]}...

Pour un devis personnalise, contactez :
📞 **1298** ou **Direction Marche Entreprises**

🔗 [Plus d'infos]({offer['url']})
"""

        # Demande generale de devis
        response = """
📋 **Demande de devis Tunisie Telecom Entreprise**

باش نعطيك الdevis الصحيح، نحتاج نعرف :

• **نوع الشركة** : PME / Grande Entreprise / Startup
• **عدد الموظفين** : Combien d'employes ?
• **الاستعمال** : Bureautique, cloud, visioconference...
• **العنوان** : Pour verifier la disponibilite fibre
• **الخدمات المطلوبة** : Internet fixe, mobile, cloud, securite...

**Services disponibles :**
- 🔵 Fibre Pro (debit jusqu'a 1 Gbps)
- 🔵 ADSL Pro (jusqu'a 20 Mbps)
- 🔵 Box 5G Pro (sans fil, immediat)
- 🔵 TT Cloud PBX (standard virtuel)
- 🔵 VPN National/International
- 🔵 Pack Pro (communication unifiee)
- 🔵 Business Tawa (applications metier)
- 🔵 Anti DDoS (securite)

📞 **Ou preferez-vous qu'un conseiller vous rappelle ?**
Appeler le **1298** ou laisser vos coordonnees.
"""
        if type_ent:
            response += f"\n\n✅ *Type d entreprise detecte : {type_ent}*"

        return response

    def _handle_facture_litige(self, text: str, entities: list) -> str:
        """Gere les litiges de facturation"""
        return """
📄 **Litige Facture - Procedure**

**Etape 1 :** Verifier votre consommation sur **My TT Business**
**Etape 2 :** Comparer avec le mois precedent
**Etape 3 :** Si anomalie constatee :

→ Ouvrir un ticket via :
   • 📞 **1298** (Support Pro)
   • 💻 **My TT Business** en ligne
   • 📧 support.pro@tunisietelecom.tn

**Infos a fournir :**
- Numero de compte client
- Numero de facture
- Description de l'anomalie

**Delai de traitement :** 5 jours ouvrables

**Modes de paiement :**
- Prelevement automatique
- Paiement en ligne (My TT Business)
- Agence TT / TT Cash
"""

    def _handle_resiliation(self, text: str, entities: list) -> str:
        """Gere les demandes de resiliation"""
        return """
📝 **Resiliation Contrat Entreprise**

**Conditions selon le service :**

| Service | Engagement | Preavis |
|---------|-----------|---------|
| ADSL Pro | 1 an | 1 mois |
| Fibre Pro | 3 ans | 3 mois |
| Pack Pro | 12-36 mois | selon contrat |
| Mobile | Selon offre | Selon contrat |

**Procedure :**
1. Envoyer une **lettre de resiliation recommandee**
2. Ou demande via **My TT Business**
3. Regulariser les factures en cours
4. Retourner le materiel loue (routeur, etc.)

⚠️ **Attention :** Des penalites peuvent s'appliquer en cas de resiliation anticipee avant la fin de l'engagement.

Pour plus d'infos : **1298** ou agence commerciale TT
"""

    def _handle_service_info(self, text: str, entities: list) -> str:
        """Gere les demandes d'info sur un service specifique"""
        services = [e['value'] for e in entities if e['type'] == 'service']

        if services:
            service_name = services[0].replace('_', ' ')
            kb_result = db_manager.search_knowledge(service_name)
            if kb_result:
                offer = kb_result[0]
                return f"""
📋 **{offer['title']}**

{offer['description']}

**Avantages principaux :**
{offer['advantages'][:500]}...

**Souscription :** La Direction Marche Entreprises, Les Espaces Entreprises, ou les Agences Commerciales

🔗 [Voir l'offre complete]({offer['url']})
"""

        # Liste des services
        return """
📋 **Services B2B Tunisie Telecom**

**Connectivite Fixe :**
- 🔵 Fibre Pro (debit jusqu'a 1 Gbps)
- 🔵 ADSL Pro (jusqu'a 20 Mbps)
- 🔵 Box 5G Pro (sans fil)
- 🔵 FASTlink (liaison dediee)
- 🔵 VPN National/International

**Mobilite :**
- 📱 Dim@Connect (data-centric)
- 📱 Optimum Plus / Select Plus
- 📱 Privilege
- 📱 E-SIM B2B

**Cloud & Securite :**
- ☁️ TT Cloud PBX (standard virtuel)
- ☁️ Advanced Cloud Services (IaaS)
- ☁️ Cloud VDC
- ☁️ Housing
- 🛡️ Anti DDoS
- 💡 Smart Lights / Smart Energy / Smart Freeze

**Applications Metier :**
- 📊 Business Tawa
- 📋 Easy Saff (gestion file d'attente)
- 📰 TT Presse
- 💳 RapidoPro (paiement mobile)
- 📦 Microsoft Office 365

Quel service vous interesse ? Donnez-moi le nom exact !
"""

    def _handle_contact_humain(self) -> str:
        """Gere les demandes de contact humain"""
        return """
👤 **Contact Conseiller Tunisie Telecom**

Vous pouvez contacter un conseiller via :

📞 **1298** - Support Pro 24/7
📞 **1200** - Service Client
📞 **1280** - Reclamation

🌐 **En ligne :**
- My TT Business : https://www.tunisietelecom.tn/entreprise/my-tt-business/
- Espace Client : https://www.tunisietelecom.tn/entreprise/espace-client/

🏢 **En agence :**
- Direction Marche Entreprises
- Espaces Entreprises
- Agences Commerciales

Un conseiller vous rappelle ? Laissez vos coordonnees :
- Nom et Prenom
- Numero de telephone
- Email professionnel
- Nom de l'entreprise
- Sujet de l'appel
"""

    def _handle_ticket(self) -> str:
        """Gere l'ouverture de ticket"""
        return """
🎫 **Ouverture de Ticket**

Vous pouvez ouvrir un ticket via :

📞 **Telephone :** 1298 (Support Pro 24/7)
💻 **En ligne :** My TT Business
📧 **Email :** support.pro@tunisietelecom.tn

**Infos necessaires :**
- Numero de compte client
- Numero de ligne concerne
- Type de probleme (Internet, Facture, Mobile, etc.)
- Description detaillee
- Urgence (normale, haute, critique)

**Delais de traitement :**
- Panne critique : 4 heures
- Panne standard : 24 heures ouvrables
- Reclamation : 5 jours ouvrables
"""

    def _rag_fallback(self, query: str) -> str:
        """Recherche dans la base de connaissances MySQL"""
        if self.qa_system:
            result = self.qa_system.run(query)
            if result and result.get("result"):
                return result["result"]

        # Recherche dans les offres
        results = db_manager.search_knowledge(query)

        if results:
            offer = results[0]
            return f"""
Je comprends votre demande. Voici ce que j'ai trouve :

**{offer['title']}** ({offer['category']})

{offer['description'][:400]}...

**Avantages :** {offer['advantages'][:200]}...

Pour plus d'informations, consultez :
🔗 {offer['url']}

Ou contactez le **1298** pour parler a un conseiller.
"""

        # Recherche dans la FAQ
        faq_results = db_manager.search_faq(query)
        if faq_results:
            faq = faq_results[0]
            db_manager.increment_faq_views(faq['id'])
            return f"""
💡 **{faq['question']}**

{faq['answer']}

Cette reponse vous a-t-elle aide ?
"""

        return """
Je suis desole, je n'ai pas trouve d information specifique sur votre demande.

Voici ce que je peux faire pour vous :
- Appeler le 1298 - Support Pro 24/7
- Ouvrir un ticket via My TT Business
- Parler a un conseiller - Direction Marche Entreprises

Ou reformulez votre question avec des mots-cles comme :
- Fibre, ADSL, Box 5G, VPN
- Cloud PBX, Pack Pro, Profix
- Facture, Devis, Panne, Resiliation
"""

    def _suggest_actions(self, intent: str, urgency: str, entities: list) -> list:
        """Suggere des actions suivantes"""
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
            actions.append({"action": "ticket_reclamation", "label": "🎫 Reclamation"})

        if intent == "info_service":
            actions.append({"action": "plus_details", "label": "ℹ️ Plus de details"})
            actions.append({"action": "devis_service", "label": "💰 Demander un devis"})

        actions.append({"action": "agent_humain", "label": "👤 Parler a un agent"})

        return actions

    def create_session(self, user_id: int = None) -> str:
        """Cree une nouvelle session de chat"""
        token = secrets.token_urlsafe(32)
        db_manager.create_chat_session(user_id=user_id, token=token)
        self.session_contexts[token] = {}
        return token

    def get_conversation_history(self, session_id: str, limit: int = 50) -> list:
        """Recupere l'historique de conversation"""
        return db_manager.get_conversation_history(session_id, limit)


# Instance singleton
chatbot_engine = TounBotEngine()
