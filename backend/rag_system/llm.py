"""
Module LLM avec support vocal multilingue pour le système RAG
Supporte OpenAI, Groq, et autres providers
"""

import logging
from typing import Dict, Any, Optional, List, Generator
import json

class LLMManager:
    """Gestionnaire de modèles de langage multi-providers"""
    
    def __init__(self, provider: str = 'openai', api_key: str = None, model: str = None):
        self.provider = provider
        self.api_key = api_key
        self.model = model
        self.logger = logging.getLogger(__name__)
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialise le client LLM selon le provider"""
        try:
            if self.provider == 'openai':
                import openai
                self.client = openai.Client(api_key=self.api_key)
                self.model = self.model or 'gpt-4o-mini'
                self.logger.info(f"Client OpenAI initialisé: {self.model}")
            
            elif self.provider == 'groq':
                from groq import Groq
                self.client = Groq(api_key=self.api_key)
                self.model = self.model or 'llama-3.3-70b-versatile'
                self.logger.info(f"Client Groq initialisé: {self.model}")
            
            elif self.provider == 'cohere':
                import cohere
                self.client = cohere.Client(api_key=self.api_key)
                self.model = self.model or 'command-r-plus'
                self.logger.info(f"Client Cohere initialisé: {self.model}")
            
            else:
                self.logger.warning(f"Provider inconnu: {self.provider}")
                self.provider = 'fallback'
        
        except Exception as e:
            self.logger.error(f"Erreur initialisation client {self.provider}: {e}")
            self.provider = 'fallback'
    
    def generate_response(self, prompt: str, system_prompt: str = None,
                         temperature: float = 0.7, max_tokens: int = 500) -> str:
        """Génère une réponse à partir d'un prompt"""
        
        if self.provider == 'fallback':
            return self._generate_fallback_response(prompt)
        
        try:
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            
            if self.provider == 'openai':
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens
                )
                return response.choices[0].message.content
            
            elif self.provider == 'groq':
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens
                )
                return response.choices[0].message.content
            
            elif self.provider == 'cohere':
                response = self.client.chat(
                    model=self.model,
                    message=prompt,
                    preamble=system_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens
                )
                return response.text
        
        except Exception as e:
            self.logger.error(f"Erreur génération réponse: {e}")
            return self._generate_fallback_response(prompt)
    
    def generate_streaming_response(self, prompt: str, system_prompt: str = None) -> Generator[str, None, None]:
        """Génère une réponse en streaming"""
        
        try:
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            
            if self.provider == 'openai':
                stream = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    stream=True
                )
                
                for chunk in stream:
                    if chunk.choices[0].delta.content:
                        yield chunk.choices[0].delta.content
            
            elif self.provider == 'groq':
                stream = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    stream=True
                )
                
                for chunk in stream:
                    if chunk.choices[0].delta.content:
                        yield chunk.choices[0].delta.content
        
        except Exception as e:
            self.logger.error(f"Erreur streaming: {e}")
            yield self._generate_fallback_response(prompt)
    
    def _generate_fallback_response(self, prompt: str) -> str:
        """Génération de réponse de secours"""
        return "Je suis désolé, je ne peux pas répondre à cette question pour le moment. Veuillez contacter le 1298 pour une assistance immédiate."
    
    def analyze_sentiment(self, text: str) -> Dict[str, Any]:
        """Analyse le sentiment d'un texte"""
        try:
            sentiment_prompt = f"""
            Analyse le sentiment de ce texte client et retourne uniquement JSON:
            {text}
            
            Format attendu:
            {{
                "sentiment": "positif|neutre|négatif",
                "confidence": 0.0-1.0,
                "emotions": ["émotion1", "émotion2"],
                "urgency": "haute|moyenne|basse"
            }}
            """
            
            response = self.generate_response(sentiment_prompt, temperature=0.3)
            
            try:
                return json.loads(response)
            except json.JSONDecodeError:
                return {
                    "sentiment": "neutre",
                    "confidence": 0.5,
                    "emotions": [],
                    "urgency": "basse"
                }
        
        except Exception as e:
            self.logger.error(f"Erreur analyse sentiment: {e}")
            return {"sentiment": "neutre", "confidence": 0.0, "emotions": [], "urgency": "basse"}


class VoiceLLM(LLMManager):
    """LLM avec capacités vocales multilingues"""
    
    def __init__(self, provider: str = 'openai', api_key: str = None, model: str = None):
        super().__init__(provider, api_key, model)
        self.voice_enabled = True
        self._initialize_voice()
    
    def _initialize_voice(self):
        """Initialise les services vocaux"""
        try:
            import os
            
            # OpenAI Speech
            self.speech_client = None
            if self.provider == 'openai' and self.api_key:
                import openai
                self.speech_client = openai.Client(api_key=self.api_key)
            
            # Langue par défaut
            self.default_language = 'ar'  # Arabe tunisien par défaut
            self.supported_languages = {
                'ar': 'ar-TN',      # Arabe tunisien
                'fr': 'fr-FR',      # Français
                'en': 'en-US',      # Anglais
                'es': 'es-ES'       # Espagnol
            }
            
            self.logger.info("Services vocaux initialisés")
        
        except Exception as e:
            self.logger.error(f"Erreur initialisation vocale: {e}")
            self.voice_enabled = False
    
    def detect_language(self, text: str) -> str:
        """Détecte la langue d'un texte"""
        import re
        
        # Détection basique des caractères arabes
        arabic_chars = len(re.findall(r'[\u0600-\u06FF]', text))
        
        if arabic_chars > len(text) * 0.3:
            return 'ar'
        elif any(word in text.lower() for word in ['hello', 'hi', 'hey']):
            return 'en'
        elif any(word in text.lower() for word in ['bonjour', 'salut', 'hello']):
            return 'fr'
        else:
            return 'ar'  # Défaut arabe tunisien
    
    def text_to_speech(self, text: str, language: str = None, 
                      voice: str = None) -> Optional[bytes]:
        """Convertit du texte en parole (TTS)"""
        if not self.voice_enabled or not self.speech_client:
            return None
        
        try:
            language = language or self.detect_language(text)
            lang_code = self.supported_languages.get(language, 'ar-TN')
            
            # Choix de la voix appropriée
            voice_map = {
                'ar': 'onyx',       # Voix masculine pour arabe
                'fr': 'nova',       # Voix féminine pour français
                'en': 'alloy'       # Voix neutre pour anglais
            }
            selected_voice = voice or voice_map.get(language, 'onyx')
            
            response = self.speech_client.audio.speech.create(
                model="tts-1",
                voice=selected_voice,
                input=text
            )
            
            audio_content = response.content
            self.logger.info(f"TTS généré: {len(text)} caractères, langue: {language}")
            return audio_content
        
        except Exception as e:
            self.logger.error(f"Erreur TTS: {e}")
            return None
    
    def speech_to_text(self, audio_data: bytes, language: str = None) -> Optional[str]:
        """Convertit la parole en texte (STT)"""
        if not self.voice_enabled or not self.speech_client:
            return None
        
        try:
            import tempfile
            import os
            
            language = language or self.default_language
            lang_code = self.supported_languages.get(language, 'ar-TN')
            
            # Créer un fichier temporaire
            with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as temp_file:
                temp_file.write(audio_data)
                temp_file_path = temp_file.name
            
            try:
                # Transcription avec Whisper
                with open(temp_file_path, 'rb') as audio_file:
                    transcript = self.speech_client.audio.transcriptions.create(
                        model="whisper-1",
                        file=audio_file,
                        language=language if len(language) == 2 else None
                    )
                
                self.logger.info(f"STT réalisé: {len(transcript.text)} caractères")
                return transcript.text
            
            finally:
                os.unlink(temp_file_path)
        
        except Exception as e:
            self.logger.error(f"Erreur STT: {e}")
            return None
    
    def generate_voice_response(self, prompt: str, system_prompt: str = None,
                                language: str = None) -> Dict[str, Any]:
        """Génère une réponse vocale complète"""
        try:
            # Générer la réponse texte
            text_response = self.generate_response(prompt, system_prompt)
            
            # Détecter la langue
            detected_language = self.detect_language(text_response)
            target_language = language or detected_language
            
            # Générer l'audio
            audio_response = self.text_to_speech(text_response, target_language)
            
            return {
                'text': text_response,
                'audio': audio_response,
                'language': target_language,
                'success': True
            }
        
        except Exception as e:
            self.logger.error(f"Erreur réponse vocale: {e}")
            return {
                'text': self._generate_fallback_response(prompt),
                'audio': None,
                'language': 'fr',
                'success': False
            }
    
    def process_voice_input(self, audio_data: bytes, context: str = None,
                           language: str = None) -> Dict[str, Any]:
        """Traite un input vocal complet"""
        try:
            # Transcrire l'audio
            transcribed_text = self.speech_to_text(audio_data, language)
            
            if not transcribed_text:
                return {
                    'transcription': None,
                    'response': None,
                    'audio': None,
                    'success': False
                }
            
            # Générer la réponse
            response_data = self.generate_voice_response(
                transcribed_text,
                context,
                language or self.detect_language(transcribed_text)
            )
            
            return {
                'transcription': transcribed_text,
                'response': response_data['text'],
                'audio': response_data['audio'],
                'language': response_data['language'],
                'success': True
            }
        
        except Exception as e:
            self.logger.error(f"Erreur traitement vocal: {e}")
            return {
                'transcription': None,
                'response': None,
                'audio': None,
                'success': False
            }
    
    def get_supported_voices(self) -> List[Dict[str, str]]:
        """Retourne la liste des voix disponibles"""
        return [
            {'code': 'onyx', 'name': 'Onyx', 'language': 'ar', 'gender': 'male'},
            {'code': 'nova', 'name': 'Nova', 'language': 'fr', 'gender': 'female'},
            {'code': 'alloy', 'name': 'Alloy', 'language': 'en', 'gender': 'neutral'},
            {'code': 'echo', 'name': 'Echo', 'language': 'en', 'gender': 'male'},
            {'code': 'fable', 'name': 'Fable', 'language': 'en', 'gender': 'neutral'},
            {'code': 'shimmer', 'name': 'Shimmer', 'language': 'en', 'gender': 'female'}
        ]