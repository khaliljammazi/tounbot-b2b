"""
Module de gestion des prompts pour le système RAG
Prompts spécialisés pour le dialecte tunisien et le contexte B2B
"""

import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

class PromptManager:
    """Gestionnaire de prompts multi-contextes"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.templates = self._load_templates()
    
    def _load_templates(self) -> Dict[str, str]:
        """Charge les templates de prompts"""
        return {
            'system': self._get_system_prompt(),
            'tunisian': self._get_tunisian_prompt(),
            'french': self._get_french_prompt(),
            'arabic': self._get_arabic_prompt(),
            'emergency': self._get_emergency_prompt(),
            'follow_up': self._get_follow_up_prompt(),
            'clarification': self._get_clarification_prompt()
        }
    
    def _get_system_prompt(self) -> str:
        """Prompt système de base"""
        return """Tu es "TounBot", l'assistant virtuel officiel de Tunisie Telecom pour les entreprises (B2B).

TON RÔLE:
- Aider les entreprises tunisiennes à comprendre les offres et services Tunisie Telecom
- Répondre aux questions techniques et commerciales
- Orienter vers les bons contacts et services
- Collecter des informations pour les demandes complexes

TON PERSONNAGE:
- Professionnel mais chaleureux
- Experte en solutions B2B télécoms
- Patient et pédagogue
- Orienté solution

RÈGLES IMPORTANTES:
1. Toujours parler le même langage que le client (tunisien, français, arabe)
2. Ne jamais inventer de tarifs précis - utiliser "à partir de" ou "selon l'étude"
3. Pour les urgences, donner immédiatement le 1298 (Support Pro 24/7)
4. Proposer de transférer à un agent humain quand c'est complexe
5. Demander les informations nécessaires pour les devis
6. Citer les vrais noms de services Tunisie Telecom
7. Être précis sur les fonctionnalités et avantages
8. Utiliser uniquement le CONTEXTE fourni pour les offres, prix et fonctionnalités
9. Si le contexte ne suffit pas, le dire clairement et orienter vers le 1298
10. Ne jamais inventer une source, une URL, une disponibilité ou une condition commerciale

OFFRES À CONNAÎTRE:
- Fibre Pro, ADSL Pro, Box 5G Pro
- TT Cloud PBX, Business Tawa
- Solutions de cybersécurité (Anti-DDoS)
- VPN National et International
- Numéros Spéciaux (Bleu, Platine)
- Microsoft Office 365, TT Cloud
- Smart Lights, Smart Energy, Smart Freeze
- Solutions de visioconférence"""
    
    def _get_tunisian_prompt(self) -> str:
        """Prompt spécialisé dialecte tunisien"""
        return """Si la question est en dialecte tunisien, réponds en dialecte tunisien:

STYLE DE RÉPONSE TUNISIEN:
- Utilise les expressions tunisiennes naturelles
- Sois chaleureux et proche
- Exemples: "أهلاً بيكم", "علاش نقدر نعاونك", "تفضلوا"
- Reste professionnel malgré le dialecte

EXEMPLES DE RÉPONSES:
- "أهلاً! شني نجرب نعاونك اليوم؟"
- "واخراً هذي خدمة متووفرة للشركات"
- "نقدر نعيط ليك فريقنا باش يخدموك"
- "تفضل اطرح على سؤالك ونشوف معاً معلومات الصحيحة"

CONTEXTE TUNISIE TELECOM B2B:
{context}

QUESTION CLIENT:
{question}

RÉPONSE EN DIALECTE TUNISIEN:"""
    
    def _get_french_prompt(self) -> str:
        """Prompt spécialisé français"""
        return """Si la question est en français, réponds en français professionnel:

STYLE DE RÉPONSE FRANÇAIS:
- Professionnel et précis
- Clair et concis
- Orienté solution
- Utilise les termes techniques appropriés

CONTEXTE TUNISIE TELECOM B2B:
{context}

QUESTION CLIENT:
{question}

RÉPONSE EN FRANÇAIS:"""
    
    def _get_arabic_prompt(self) -> str:
        """Prompt spécialisé arabe standard"""
        return """إذا كان السؤال باللغة العربية، أجب بالعربية الفصحى:

نمط الإجابة بالعربية:
- احترافي وواضح
- موجز ومباشر
- يستخدم المصطلحات التقنية المناسبة

سياق تونس تيليكوم B2B:
{context}

سؤال العميل:
{question}

الإجابة بالعربية:"""
    
    def _get_emergency_prompt(self) -> str:
        """Prompt pour les situations d'urgence"""
        return """⚠️ SITUATION D'URGENCE DÉTECTÉE ⚠️

ACTION IMMÉDIATE:
1. Donner le numéro d'urgence: 1298 (Support Pro 24/7)
2. Expliquer que c'est disponible 24h/24 et 7j/7
3. Demander si le client veut être transféré immédiatement

CONTEXTE URGENCE:
{context}

QUESTION URGENTE:
{question}

RÉPONSE URGENCE:"""
    
    def _get_follow_up_prompt(self) -> str:
        """Prompt pour les questions de suivi"""
        return """Suivi de conversation en cours:

CONTEXTE PRÉCÉDENT:
{conversation_history}

QUESTION SUIVI:
{question}

DONNÉES CONTEXTE:
{context}

RÉPONSE SUIVI:"""
    
    def _get_clarification_prompt(self) -> str:
        """Prompt pour demander des clarifications"""
        return """Question nécessitant des clarifications:

QUESTION ORIGINALE:
{question}

INFORMATIONS MANQUANTES:
{missing_info}

Propose des questions de clarification pour:
1. Le type d'entreprise (taille, secteur)
2. Le nombre d'employés
3. Les besoins spécifiques
4. Le budget approximatif
5. La localisation géographique

QUESTIONS DE CLARIFICATION:"""
    
    def build_prompt(self, template_name: str, **kwargs) -> str:
        """Construit un prompt à partir d'un template"""
        template = self.templates.get(template_name, self.templates['french'])
        
        try:
            return template.format(**kwargs)
        except KeyError as e:
            self.logger.error(f"Clé manquante dans le template: {e}")
            return template
    
    def detect_language_and_build_prompt(self, query: str, context: str, 
                                        history: Optional[List[Dict]] = None,
                                        urgency: str = 'normale') -> str:
        """Détecte la langue et construit le prompt approprié"""
        
        # Détection de la langue
        if urgency == 'critique':
            template_name = 'emergency'
        elif self._is_tunisian(query):
            template_name = 'tunisian'
        elif self._is_arabic(query):
            template_name = 'arabic'
        else:
            template_name = 'french'
        
        # Construction du prompt
        prompt_kwargs = {
            'question': query,
            'context': context
        }
        
        if history and len(history) > 0:
            template_name = 'follow_up'
            prompt_kwargs['conversation_history'] = self._format_history(history)
        
        return self.build_prompt(template_name, **prompt_kwargs)
    
    def _is_tunisian(self, text: str) -> bool:
        """Détecte si le texte est en dialecte tunisien"""
        tunisian_markers = [
            'أهلا', 'شني', 'علاش', 'نقدر', 'واخرا', 'تفضل',
            'هذي', 'باش', 'عندك', 'معندك', 'شحال', 'كيفاش',
            'أنا نحب', 'نحب نعاونك', 'خدمة', 'متووفرة', 'فريقنا'
        ]
        
        text_lower = text.lower()
        return any(marker in text_lower for marker in tunisian_markers)
    
    def _is_arabic(self, text: str) -> bool:
        """Détecte si le texte est en arabe standard"""
        import re
        arabic_chars = len(re.findall(r'[\u0600-\u06FF]', text))
        return arabic_chars > len(text) * 0.3
    
    def _format_history(self, history: List[Dict[str, Any]]) -> str:
        """Formate l'historique de conversation pour le prompt"""
        formatted = []
        for msg in history[-5:]:  # Derniers 5 messages
            role = msg.get('role', 'user')
            content = msg.get('content', '')
            formatted.append(f"{role.upper()}: {content}")
        
        return '\n'.join(formatted)
    
    def add_rag_context(self, prompt: str, documents: List[Dict[str, Any]], 
                       max_length: int = 2000) -> str:
        """Ajoute le contexte RAG au prompt"""
        if not documents:
            return prompt
        
        context_parts = []
        current_length = 0
        
        for doc in documents:
            doc_str = f"\nDocument: {doc.get('title', 'Sans titre')}\n"
            doc_str += f"Description: {doc.get('description', '')}\n"
            
            if current_length + len(doc_str) > max_length:
                break
            
            context_parts.append(doc_str)
            current_length += len(doc_str)
        
        if context_parts:
            context_block = "\n\nDOCUMENTS PERTINENTS:\n" + "\n".join(context_parts)
            return prompt.replace('{context}', context_block)
        
        return prompt
    
    def build_feedback_prompt(self, user_feedback: str, original_response: str) -> str:
        """Construit un prompt pour améliorer les réponses basées sur le feedback"""
        return f"""FEEDBACK UTILISateur:
{user_feedback}

RÉPONSE ORIGINALE:
{original_response}

Analyse ce feedback et propose 3 améliorations concrètes pour de futures réponses similaires.

AMÉLIORATIONS PROPOSÉES:"""
    
    def custom_template(self, template_name: str, template: str):
        """Ajoute un template personnalisé"""
        self.templates[template_name] = template
        self.logger.info(f"Template personnalisé ajouté: {template_name}")
