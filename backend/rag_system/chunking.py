"""
Module de chunking (découpage) de documents pour le système RAG
Supporte plusieurs stratégies: token-based, semantic, paragraph-based
"""

import re
import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

@dataclass
class DocumentChunk:
    """Représente un chunk de document"""
    id: str
    content: str
    metadata: Dict[str, Any]
    source_doc_id: Optional[str] = None
    chunk_index: int = 0
    
class DocumentChunker:
    """Gestionnaire de découpage de documents en chunks"""
    
    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 50):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.logger = logging.getLogger(__name__)
    
    def chunk_by_paragraphs(self, document: Dict[str, Any]) -> List[DocumentChunk]:
        """Découpe un document par paragraphes"""
        content = document.get('description', '') + ' ' + document.get('advantages', '')
        paragraphs = re.split(r'\n+', content.strip())
        
        chunks = []
        chunk_content = ""
        
        for i, para in enumerate(paragraphs):
            if len(chunk_content) + len(para) > self.chunk_size:
                if chunk_content:
                    chunks.append(self._create_chunk(chunk_content, document, len(chunks)))
                chunk_content = para
            else:
                chunk_content += "\n" + para if chunk_content else para
        
        if chunk_content:
            chunks.append(self._create_chunk(chunk_content, document, len(chunks)))
        
        return chunks
    
    def chunk_by_tokens(self, document: Dict[str, Any]) -> List[DocumentChunk]:
        """Découpe un document par tokens approximatifs"""
        content = self._prepare_content(document)
        words = content.split()
        
        chunks = []
        current_chunk = []
        current_length = 0
        
        for i, word in enumerate(words):
            current_chunk.append(word)
            current_length += len(word)
            
            if current_length >= self.chunk_size:
                chunks.append(self._create_chunk(' '.join(current_chunk), document, len(chunks)))
                current_chunk = words[max(0, i - self.chunk_overlap):i+1]
                current_length = sum(len(w) for w in current_chunk)
        
        if current_chunk:
            chunks.append(self._create_chunk(' '.join(current_chunk), document, len(chunks)))
        
        return chunks
    
    def chunk_semantic(self, document: Dict[str, Any]) -> List[DocumentChunk]:
        """Découpe sémantiquement basé sur les phrases et sections"""
        content = self._prepare_content(document)
        
        # Découpage par phrases et sections logiques
        sentences = re.split(r'[.!?]+\s+', content)
        
        chunks = []
        current_chunk = []
        current_size = 0
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            # Nouvelle section si changement de sujet détecté
            if self._is_section_transition(sentence):
                if current_chunk:
                    chunks.append(self._create_chunk(' '.join(current_chunk), document, len(chunks)))
                    current_chunk = []
                    current_size = 0
            
            current_chunk.append(sentence)
            current_size += len(sentence)
            
            if current_size >= self.chunk_size:
                chunks.append(self._create_chunk(' '.join(current_chunk), document, len(chunks)))
                current_chunk = current_chunk[-self.chunk_overlap:] if self.chunk_overlap > 0 else []
                current_size = sum(len(s) for s in current_chunk)
        
        if current_chunk:
            chunks.append(self._create_chunk(' '.join(current_chunk), document, len(chunks)))
        
        return chunks
    
    def chunk_hierarchical(self, document: Dict[str, Any]) -> List[DocumentChunk]:
        """Découpage hiérarchique avec metadata enrichie"""
        content = self._prepare_content(document)
        
        # Identification des sections
        sections = self._identify_sections(content)
        
        chunks = []
        for section_name, section_content in sections.items():
            section_chunks = self.chunk_by_tokens({
                **document,
                'description': section_content,
                'section': section_name
            })
            chunks.extend(section_chunks)
        
        return chunks
    
    def _prepare_content(self, document: Dict[str, Any]) -> str:
        """Prépare le contenu pour le chunking"""
        parts = []
        
        if document.get('title'):
            parts.append(f"TITLE: {document['title']}")
        if document.get('category'):
            parts.append(f"CATEGORY: {document['category']}")
        if document.get('subcategory'):
            parts.append(f"SUBCATEGORY: {document['subcategory']}")
        if document.get('description'):
            parts.append(f"DESCRIPTION: {document['description']}")
        if document.get('advantages'):
            parts.append(f"ADVANTAGES: {document['advantages']}")
        if document.get('price'):
            parts.append(f"PRICE: {document['price']}")
        
        return '\n\n'.join(parts)
    
    def _create_chunk(self, content: str, document: Dict[str, Any], index: int) -> DocumentChunk:
        """Crée un chunk de document"""
        import hashlib
        chunk_id = hashlib.md5(f"{document.get('id', '')}_{index}_{content[:50]}".encode()).hexdigest()[:16]
        
        metadata = {
            **document.get('metadata', {}),
            'title': document.get('title', ''),
            'category': document.get('category', ''),
            'subcategory': document.get('subcategory', ''),
            'url': document.get('url', ''),
            'chunk_size': len(content),
            'chunk_method': 'semantic'
        }
        
        return DocumentChunk(
            id=chunk_id,
            content=content.strip(),
            metadata=metadata,
            source_doc_id=document.get('id'),
            chunk_index=index
        )
    
    def _is_section_transition(self, text: str) -> bool:
        """Détecte si le texte marque une transition de section"""
        transition_patterns = [
            r'^\s*[A-Z]{2,}:',  # TITRES EN MAJUSCULES
            r'^\s*\d+\.',  # Listes numérotées
            r'^\s*[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*:',  # Titres comme "Description:"
            r'^\s*[•\-\*]',  # Listes à puces
        ]
        return any(re.match(pattern, text) for pattern in transition_patterns)
    
    def _identify_sections(self, content: str) -> Dict[str, str]:
        """Identifie les sections principales dans un document"""
        sections = {'main': ''}
        current_section = 'main'
        
        lines = content.split('\n')
        for line in lines:
            if re.match(r'^[A-Z]{2,}:', line.strip()):
                current_section = line.strip().replace(':', '').lower()
                sections[current_section] = ''
            else:
                sections[current_section] += line + '\n'
        
        return sections