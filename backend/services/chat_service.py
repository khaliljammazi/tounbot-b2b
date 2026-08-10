"""Grounded chat orchestration."""

import time

from backend.api.chatbot import _classify_intent, _detect_urgency, _suggest_actions
from backend.rag_system.dialect_processor import TunisianDialectProcessor
from backend.rag_system.llm import LLMManager
from backend.repositories.conversation_repository import ConversationRepository
from backend.services.hybrid_rag import HybridRagService
from backend.utils.config import GROQ_API_KEY, OPENAI_API_KEY


class ChatService:
    def __init__(self, conversations=None, rag=None):
        self.conversations = conversations or ConversationRepository()
        self.rag = rag or HybridRagService()
        self.dialect = TunisianDialectProcessor()

    def send(self, user_id, request):
        from backend.utils.runtime_settings import get_setting
        support_number = get_setting("tunisietelecom.support_number")
        started = time.perf_counter()
        conversation_id = request.conversation_id
        created = not conversation_id
        if conversation_id:
            self.conversations.assert_owner(conversation_id, user_id)
        else:
            conversation_id = self.conversations.create(user_id)
        if created:
            title = request.message.strip().replace("\n", " ")[:80]
            self.conversations.rename(conversation_id, user_id, title)

        normalized = self.dialect.normalize(request.message)
        entities = self.dialect.extract_entities_b2b(normalized)
        intent = _classify_intent(normalized, entities)
        urgency = _detect_urgency(normalized, intent)
        hits, evidence_sufficient, evidence = self.rag.evidence(normalized)
        policy_support = urgency == "critique" or intent in {
            "panne", "contact_humain", "resiliation"
        }

        if policy_support:
            answer = (
                "Pour cette demande, contactez directement le support entreprises "
                f"Tunisie Telecom au {support_number} afin d’obtenir une prise en charge vérifiée."
            )
            hits = []
        elif not evidence_sufficient:
            answer = (
                "Je ne dispose pas d’une source officielle suffisante pour répondre. "
                f"Veuillez contacter le support entreprises au {support_number}."
            )
            # Des candidats faibles peuvent aider au diagnostic, mais ils ne
            # doivent jamais apparaître comme preuves d'une réponse refusée.
            hits = []
        else:
            context = self.rag.context(hits if evidence_sufficient else [])
            response_language = {
                "ar-TN": (
                    "dialecte tunisien (Derja) naturel, écrit uniquement en alphabet "
                    "arabe tunisien. N'utilise pas l'arabe standard sauf pour les noms "
                    "officiels. Emploie des tournures tunisiennes comme شنوّة، تنجّم، "
                    "يلزم، متاع، باش، خاطر، عنا، نعاونك، تفضّل"
                ),
                "ar": "arabe standard",
                "fr-FR": "français",
            }.get(request.language, "français")
            tunisian_rules = (
                "\nPour ar-TN: écris comme un conseiller tunisien professionnel parle "
                "réellement. Interdiction d'utiliser les tournures MSA يرجى، تتوفر لدي، "
                "لهذا الطلب، يمكنكم. Utilise à la place تنجّم، عنا، يلزمك، بالنسبة "
                "للطلب هذا. Garde les prix, noms d'offres et citations exactement tels "
                "qu'ils figurent dans le contexte."
                if request.language == "ar-TN" else ""
            )
            system = (
                "Tu es TounBot, assistant B2B Tunisie Telecom. Réponds dans la langue "
                "du client, uniquement avec le CONTEXTE. Cite les sources comme [1]. "
                "N'invente jamais prix, disponibilité ou conditions. Si le contexte "
                f"est insuffisant, dis-le et indique le {support_number}."
                f"{tunisian_rules}"
            )
            prompt = (
                f"LANGUE OBLIGATOIRE DE LA RÉPONSE: {response_language}\n\n"
                f"CONTEXTE:\n{context}\n\nQUESTION:\n{normalized}"
            )
            provider = get_setting("llm.provider")
            answer = LLMManager(
                provider=provider,
                api_key=OPENAI_API_KEY if provider == "openai" else GROQ_API_KEY,
                model=get_setting("llm.model")
            ).generate_response(prompt, system, temperature=0.2, max_tokens=600)

        if request.language == "ar-TN" and policy_support:
            answer = (
                "بالنسبة للطلب هذا، أحسن حلّ إنّك تكلّم مباشرة مصلحة الحرفاء للمؤسّسات "
                "متاع اتصالات تونس على 1298، باش يعاونوك بمعلومة مؤكّدة."
            )
        elif request.language == "ar-TN" and not evidence_sufficient:
            answer = (
                "ما لقيتش في المصادر الرسمية اللي عندي معلومة كافية باش نجاوبك بالضبط. "
                "تنجّم تكلّم مصلحة المؤسّسات على 1298 باش تتأكّد."
            )
        elif request.language == "ar" and policy_support:
            answer = (
                "لهذا الطلب، يرجى الاتصال مباشرة بمركز خدمات المؤسسات لاتصالات تونس "
                "على الرقم 1298 للحصول على مساعدة مؤكدة."
            )
        elif request.language == "ar" and not evidence_sufficient:
            answer = (
                "لا تتوفر لديّ معلومات رسمية كافية للإجابة عن هذا السؤال. "
                "يرجى الاتصال بخدمة المؤسسات على الرقم 1298."
            )

        answer = answer.replace("1298", support_number)

        citations = [
            {
                "document_id": hit.document_id,
                "chunk_id": hit.chunk_id,
                "title": hit.title,
                "url": hit.url,
                "excerpt": hit.content[:320],
                "channel": hit.channel,
                "score": hit.score,
            }
            for hit in hits
        ]
        self.conversations.add_message(
            conversation_id, "user", request.message,
            {"intent": intent, "entities": entities},
        )
        message_id = self.conversations.add_message(
            conversation_id, "assistant", answer,
            {"urgency": urgency, "citations": citations},
        )
        if not evidence_sufficient and not policy_support:
            with self.conversations.db.get_cursor() as cursor:
                cursor.execute("""
                    SELECT id FROM unanswered_questions
                    WHERE normalized_question=%s AND status IN ('open','planned') LIMIT 1
                """, (normalized,))
                existing = cursor.fetchone()
                if existing:
                    cursor.execute("""
                        UPDATE unanswered_questions
                        SET occurrences=occurrences+1, last_seen_at=NOW(),
                            conversation_id=%s, user_id=%s, top_score=%s
                        WHERE id=%s
                    """, (conversation_id, user_id, evidence["top_score"], existing["id"]))
                else:
                    cursor.execute("""
                        INSERT INTO unanswered_questions
                            (conversation_id,user_id,question,normalized_question,
                             language,intent,reason,top_score)
                        VALUES(%s,%s,%s,%s,%s,%s,%s,%s)
                    """, (conversation_id, user_id, request.message, normalized,
                          request.language, intent, evidence["reason"], evidence["top_score"]))
        return {
            "success": True,
            "conversation_id": conversation_id,
            "message_id": message_id,
            "answer": answer,
            "intent": intent,
            "urgency": urgency,
            "citations": citations,
            "suggested_actions": _suggest_actions(intent, urgency, entities),
            "timing_ms": round((time.perf_counter() - started) * 1000),
        }
