"""
API endpoints pour le chatbot
"""

from flask import Blueprint, request, jsonify, session
import logging
import uuid
from .auth import login_required

chatbot_bp = Blueprint('chatbot', __name__)
logger = logging.getLogger(__name__)

@chatbot_bp.route('/api/chatbot/message', methods=['POST'])
@login_required
def api_send_message():
    """Envoyer un message au chatbot"""
    from ..rag_system.llm import LLMManager, VoiceLLM
    from ..rag_system.retrieval import DocumentRetriever
    from ..rag_system.prompt import PromptManager
    from ..rag_system.dialect_processor import TunisianDialectProcessor
    from ..utils.database import DatabaseManager
    from ..utils.config import LLM_PROVIDER, LLM_MODELS, OPENAI_API_KEY, GROQ_API_KEY
    
    db_manager = DatabaseManager()
    data = request.get_json(silent=True) or {}
    
    message = data.get('message', '').strip()
    session_id = data.get('session_id')
    use_voice = data.get('use_voice', False)
    language = data.get('language', 'auto')
    
    if not message:
        return jsonify({'error': 'Message requis'}), 400
    if len(message) > 4000:
        return jsonify({'error': 'Message trop long (maximum 4000 caractères)'}), 400
    
    try:
        # Initialiser les composants RAG
        dialect_processor = TunisianDialectProcessor()
        retriever = DocumentRetriever('mysql', db_manager)
        prompt_manager = PromptManager()
        
        # Choisir le LLM (voix ou texte)
        if use_voice:
            llm = VoiceLLM(
                provider=LLM_PROVIDER,
                api_key=OPENAI_API_KEY if LLM_PROVIDER == 'openai' else GROQ_API_KEY,
                model=LLM_MODELS.get(LLM_PROVIDER)
            )
        else:
            llm = LLMManager(
                provider=LLM_PROVIDER,
                api_key=OPENAI_API_KEY if LLM_PROVIDER == 'openai' else GROQ_API_KEY,
                model=LLM_MODELS.get(LLM_PROVIDER)
            )
        
        # Créer ou récupérer la conversation
        user_id = session.get('user_id')
        conversation_id = data.get('conversation_id')
        
        if conversation_id and not db_manager.conversation_belongs_to_user(conversation_id, user_id):
            return jsonify({'error': 'Conversation non trouvée'}), 404
        if not conversation_id and user_id:
            conversation_id = db_manager.create_conversation(user_id, session_id)
        
        # Récupérer l'historique de conversation
        history = []
        if conversation_id:
            messages = db_manager.get_conversation_history(conversation_id, limit=5)
            for msg in messages:
                history.append({
                    'role': msg['role'],
                    'content': msg['content']
                })
        
        # Traitement du message
        # 1. Détection du dialecte et normalisation
        detected_script = dialect_processor.detect_script(message)
        normalized_message = dialect_processor.normalize(message)
        
        # 2. Extraction des entités
        entities = dialect_processor.extract_entities_b2b(normalized_message)
        
        # 3. Classification de l'intention
        intent = _classify_intent(normalized_message, entities)
        
        # 4. Détection de l'urgence
        urgency = _detect_urgency(normalized_message, intent)
        
        # 5. Récupération du contexte RAG
        documents = retriever.retrieve(normalized_message, top_k=5)
        context = '\n\n---\n\n'.join(
            retriever._format_document_context(document) for document in documents
        )
        sources = [{
            'id': document.get('id'),
            'title': document.get('title'),
            'url': document.get('url'),
            'category': document.get('category'),
            'relevance': float(document.get('relevance_score', document.get('relevance', 0)) or 0),
        } for document in documents]
        
        # 6. Construction du prompt
        system_prompt = prompt_manager.templates['system']
        user_prompt = prompt_manager.detect_language_and_build_prompt(
            normalized_message, context, history, urgency
        )
        
        # 7. Génération de la réponse
        if not context and urgency != 'critique':
            response_text = (
                "Je n’ai pas trouvé d’information suffisamment fiable dans la base de "
                "connaissances pour répondre. Contactez le 1298 pour une confirmation."
            )
            response_audio = None
            response_language = detected_script
            success = True
        elif use_voice:
            response_data = llm.generate_voice_response(
                user_prompt, system_prompt, language
            )
            
            response_text = response_data['text']
            response_audio = response_data['audio']
            response_language = response_data['language']
            success = response_data['success']
        else:
            response_text = llm.generate_response(
                user_prompt, system_prompt
            )
            response_audio = None
            response_language = dialect_processor.detect_script(message)
            success = True
        
        # 8. Actions suggérées
        suggested_actions = _suggest_actions(intent, urgency, entities)
        
        # 9. Sauvegarder le message et la réponse
        if conversation_id:
            db_manager.save_conversation_message(
                conversation_id, 'user', message,
                {'entities': entities, 'intent': intent}
            )
            
            db_manager.save_conversation_message(
                conversation_id, 'assistant', response_text,
                {'urgency': urgency, 'language': response_language}
            )
            db_manager.update_conversation_summary(
                conversation_id, message, response_text, intent, entities, urgency
            )
        
        logger.info(f"Message traité: intent={intent}, urgency={urgency}, voice={use_voice}")
        
        # Préparer la réponse
        result = {
            'success': success,
            'response': response_text,
            'conversation_id': conversation_id,
            'intent': intent,
            'entities': entities,
            'urgency': urgency,
            'language': response_language,
            'script_detected': detected_script,
            'suggested_actions': suggested_actions,
            'escalation_needed': urgency == 'critique' or intent == 'contact_humain',
            'sources': sources
        }
        
        # Ajouter l'audio si demandé
        if use_voice and response_audio:
            import base64
            result['audio'] = base64.b64encode(response_audio).decode('utf-8')
            result['audio_format'] = 'mp3'
        
        return jsonify(result)
    
    except Exception as e:
        logger.error(f"Erreur traitement message: {e}")
        return jsonify({
            'success': False,
            'error': 'Erreur lors du traitement du message',
            'response': 'Désolé, une erreur est survenue. Veuillez réessayer ou contacter le 1298.'
        }), 500

@chatbot_bp.route('/api/chatbot/voice', methods=['POST'])
@login_required
def api_voice_input():
    """Compatibility notice: voice processing moved to asynchronous v1 APIs."""
    return jsonify({
        'error': 'Endpoint vocal remplacé',
        'code': 'voice_api_moved',
        'use': '/api/v1/voice/transcriptions'
    }), 410

def _legacy_api_voice_input_removed():
    """Ancienne implémentation conservée hors routage pour référence de migration."""
    from ..rag_system.llm import VoiceLLM
    from ..utils.config import OPENAI_API_KEY, GROQ_API_KEY, LLM_PROVIDER, LLM_MODELS
    
    data = request.get_json(silent=True) or {}
    
    audio_data = data.get('audio_data')
    language = data.get('language', 'auto')
    session_id = data.get('session_id')
    requested_conversation_id = data.get('conversation_id')
    
    if not audio_data:
        return jsonify({'error': 'Audio data requis'}), 400
    
    try:
        import base64
        
        # Décoder l'audio
        audio_bytes = base64.b64decode(audio_data)
        
        # Initialiser le LLM vocal
        llm = VoiceLLM(
            provider=LLM_PROVIDER,
            api_key=OPENAI_API_KEY if LLM_PROVIDER == 'openai' else GROQ_API_KEY,
            model=LLM_MODELS.get(LLM_PROVIDER)
        )
        
        # Traiter l'input vocal
        result = llm.process_voice_input(audio_bytes, language=language)
        
        if result['success']:
            # Créer une nouvelle conversation ou utiliser l'existante
            from ..utils.database import DatabaseManager
            db_manager = DatabaseManager()
            
            user_id = session.get('user_id')
            conversation_id = requested_conversation_id
            if conversation_id and not db_manager.conversation_belongs_to_user(conversation_id, user_id):
                return jsonify({'error': 'Conversation non trouvée'}), 404
            if not conversation_id and user_id:
                conversation_id = db_manager.create_conversation(user_id, session_id)
            
            # Sauvegarder le message transcrit
            if conversation_id and result['transcription']:
                db_manager.save_conversation_message(
                    conversation_id, 'user', result['transcription'],
                    {'input_type': 'voice', 'language': result['language']}
                )
            
            # Sauvegarder la réponse
            if conversation_id and result['response']:
                db_manager.save_conversation_message(
                    conversation_id, 'assistant', result['response'],
                    {'output_type': 'voice', 'language': result['language']}
                )
            
            # Encoder l'audio de réponse
            audio_base64 = base64.b64encode(result['audio']).decode('utf-8') if result['audio'] else None
            
            return jsonify({
                'success': True,
                'transcription': result['transcription'],
                'response': result['response'],
                'audio': audio_base64,
                'audio_format': 'mp3',
                'language': result['language'],
                'conversation_id': conversation_id
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Erreur lors du traitement vocal',
                'message': 'Désolé, je n\'ai pas pu comprendre votre message.'
            }), 500
    
    except Exception as e:
        logger.error(f"Erreur traitement vocal: {e}")
        return jsonify({
            'success': False,
            'error': 'Erreur lors du traitement vocal'
        }), 500

@chatbot_bp.route('/api/chatbot/conversations', methods=['GET'])
@login_required
def api_get_conversations():
    """Récupérer les conversations de l'utilisateur"""
    from ..utils.database import DatabaseManager
    from .auth import login_required
    
    @login_required
    def decorated_function():
        db_manager = DatabaseManager()
        user_id = session.get('user_id')
        limit = request.args.get('limit', 20, type=int)
        
        try:
            conversations = db_manager.get_user_conversations(user_id, limit)
            return jsonify({
                'success': True,
                'conversations': conversations,
                'count': len(conversations)
            })
        except Exception as e:
            logger.error(f"Erreur récupération conversations: {e}")
            return jsonify({'error': 'Erreur lors de la récupération des conversations'}), 500
    
    return decorated_function()

@chatbot_bp.route('/api/chatbot/conversations/<int:conversation_id>', methods=['GET'])
@login_required
def api_get_conversation(conversation_id):
    """Récupérer les détails d'une conversation"""
    from ..utils.database import DatabaseManager
    
    db_manager = DatabaseManager()
    
    try:
        if not db_manager.conversation_belongs_to_user(conversation_id, session['user_id']):
            return jsonify({'error': 'Conversation non trouvée'}), 404
        messages = db_manager.get_conversation_history(conversation_id, limit=100)
        return jsonify({
            'success': True,
            'messages': messages,
            'conversation_id': conversation_id
        })
    except Exception as e:
        logger.error(f"Erreur récupération conversation: {e}")
        return jsonify({'error': 'Erreur lors de la récupération de la conversation'}), 500

@chatbot_bp.route('/api/chatbot/feedback', methods=['POST'])
@login_required
def api_submit_feedback():
    """Enregistre un feedback sur une conversation de l'utilisateur."""
    from ..utils.database import DatabaseManager

    data = request.get_json(silent=True) or {}
    conversation_id = data.get('conversation_id')
    feedback_type = data.get('feedback_type')
    rating = data.get('rating')
    comment = (data.get('comment') or '').strip()
    if not isinstance(conversation_id, int):
        return jsonify({'error': 'conversation_id invalide'}), 400
    if feedback_type not in {'thumbs_up', 'thumbs_down', 'rating'}:
        return jsonify({'error': 'Type de feedback invalide'}), 400
    if rating is not None and (not isinstance(rating, int) or not 1 <= rating <= 5):
        return jsonify({'error': 'La note doit être comprise entre 1 et 5'}), 400
    if len(comment) > 2000:
        return jsonify({'error': 'Commentaire trop long'}), 400

    db_manager = DatabaseManager()
    user_id = session['user_id']
    if not db_manager.conversation_belongs_to_user(conversation_id, user_id):
        return jsonify({'error': 'Conversation non trouvée'}), 404
    if not db_manager.submit_feedback(
        user_id, conversation_id, feedback_type, rating, comment or None
    ):
        return jsonify({'error': 'Impossible d’enregistrer le feedback'}), 500
    return jsonify({'success': True}), 201

@chatbot_bp.route('/api/chatbot/languages', methods=['GET'])
def api_get_languages():
    """Récupérer les langues supportées"""
    languages = [
        {'code': 'ar-TN', 'name': 'Arabe Tunisien', 'native': 'العربية التونسية'},
        {'code': 'fr-FR', 'name': 'Français', 'native': 'Français'},
        {'code': 'en-US', 'name': 'English', 'native': 'English'},
        {'code': 'es-ES', 'name': 'Español', 'native': 'Español'}
    ]
    
    return jsonify({
        'success': True,
        'languages': languages,
        'default': 'ar-TN'
    })

@chatbot_bp.route('/api/chatbot/voices', methods=['GET'])
def api_get_voices():
    """Récupérer les voix disponibles"""
    from ..rag_system.llm import VoiceLLM
    
    llm = VoiceLLM()
    voices = llm.get_supported_voices()
    
    return jsonify({
        'success': True,
        'voices': voices
    })

# ==================== HELPER FUNCTIONS ====================

def _classify_intent(message: str, entities: list) -> str:
    """Classification de l'intention du message"""
    message_lower = message.lower()
    
    intent_patterns = {
        'panne': ['panne', 'coupe', 'mochkel', 'مشكل', 'قطع', 'عطب',
                  'ma yemchich', 'ma temchich', 'wa9ef', 'لا يعمل', 'ne marche pas'],
        'devis': ['devis', 'prix', 'tarif', 'chhal', 'شحال', 'combien', 'coût', 'besoin devis'],
        'facture': ['facture', 'fatura', 'فاتورة', 'payer', 'paiement', 'facturation'],
        'resiliation': ['resilier', 'résilier', 'résiliation', 'fermer', 'annuler', 'تغلق'],
        'nouveau_contrat': ['nouveau', 'creation', 'créer', 'souscrire', 'abonnement', 'جديد'],
        'contact_humain': ['humain', 'agent', 'conseiller', 'technicien', 'taknik',
                           'personne', 'تكنيسيان'],
        'info_offre': ['offre', 'service', 'solution', 'produit', 'pack', 'باك'],
        'assistance': ['aide', 'help', 'support', 'assistance', 'مساعدة', 'ساعدني']
    }
    
    for intent, patterns in intent_patterns.items():
        if any(pattern in message_lower for pattern in patterns):
            return intent
    
    return 'info_generale'

def _detect_urgency(message: str, intent: str) -> str:
    """Détection du niveau d'urgence"""
    urgency_patterns = {
        'critique': ['urgent', 'urgence', 'immédiat', 'tout de suite', 'فورا', 'حالا',
                     'مستعجل'],
        'haute': ['rapidement', 'vite', 'besoin', 'problème', 'سرعة'],
        'normale': ['info', 'information', 'savoir', 'question', 'سؤال']
    }
    
    message_lower = message.lower()
    
    if intent == 'panne':
        for pattern in urgency_patterns['critique']:
            if pattern in message_lower:
                return 'critique'
        return 'haute'
    
    for level, patterns in urgency_patterns.items():
        if any(pattern in message_lower for pattern in patterns):
            return level
    
    return 'normale'

def _suggest_actions(intent: str, urgency: str, entities: list) -> list:
    """Suggère des actions contextuelles"""
    actions = []
    
    if urgency == 'critique' or intent == 'panne':
        actions.append({
            'type': 'emergency_call',
            'label': 'Appeler le 1298',
            'action': 'call',
            'value': '1298'
        })
    
    if intent == 'devis':
        actions.append({
            'type': 'form',
            'label': 'Demander un devis',
            'action': 'open_form',
            'form_id': 'quote_request'
        })
    
    if intent == 'contact_humain':
        actions.append({
            'type': 'contact',
            'label': 'Contacter un agent',
            'action': 'transfer',
            'target': 'human_agent'
        })
    
    if intent == 'info_offre':
        actions.append({
            'type': 'catalog',
            'label': 'Voir le catalogue',
            'action': 'navigate',
            'target': '/catalog'
        })
    
    return actions
