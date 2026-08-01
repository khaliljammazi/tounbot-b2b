"""
Processeur pour le dialecte tunisien (latin + arabe script)
"""

import re


class TunisianDialectProcessor:
    """
    Traitement du dialecte tunisien pour le chatbot B2B
    """

    # Mapping latin ↔ arabe pour normalisation
    LATIN_TO_ARABE = {
        '3': 'ع', '7': 'ح', '5': 'خ', '2': 'ء/أ/إ/آ',
        '9': 'ق', '8': 'غ', '4': 'غ', '6': 'ط'
    }

    # Variantes dialectales B2B spécifiques Tunisie Telecom
    VARIANTS = {
        # Services fixes
        'adsl_pro': ['adsl', 'أدسل', 'ادسل', 'l\'adsl', 'adsl pro'],
        'fibre_pro': ['fibre', 'fibra', 'الفايبر', 'فايبر', 'fibre optique', 'fibre pro'],
        'fast_link': ['fast link', 'fastlink', 'فاست لينك'],
        'box_5g_pro': ['box 5g', 'box 5g pro', 'بوكس 5جي'],
        
        # Services mobiles
        'esim_b2b': ['esim', 'e-sim', 'إيسيم'],
        'acs': ['acs', 'أي سي إس'],
        
        # Services cloud & sécurité
        'tt_cloud_pbx': ['cloud pbx', 'tt cloud', 'سنترال', 'pbx'],
        'anti_ddos': ['anti ddos', 'antiddos', 'حماية'],
        'smart_lights': ['smart lights', 'smart light', 'إضاءة ذكية'],
        
        # Applications métier
        'business_tawa': ['business tawa', 'tawa', 'تاوة'],
        'rapidopro': ['rapidopro', 'رابيدو برو'],
        
        # Termes généraux B2B
        'entreprise': ['entreprise', 'sharika', 'شركة', 'société', 'l\'entreprise', 'business'],
        'facture': ['facture', 'fatura', 'فاتورة', 'فاكتورة', 'الفاتورة'],
        'panne': ['panne', 'mochkel', 'مشكل', 'مشكلة', 'قطع', 'ma yemchich'],
        'technicien': ['technicien', 'taknik', 'تكنيسيان', 'تقني'],
        'ticket': ['ticket', 'tikit', 'طيكي', 'تيكي', 'ticket support'],
        'devis': ['devis', 'devis', 'عرض سعر', 'شحال'],
        'reclamation': ['réclamation', 'شكوى', 'reclamation'],
    }

    def __init__(self):
        # Compiler les patterns pour extraction rapide
        self._compile_patterns()

    def _compile_patterns(self):
        """Compile les regex pour extraction d'entités"""
        # Numéro de ligne (mobile TT : 9xxxxxxx, fixe : 7xxxxxxx ou 3xxxxxxx)
        self.phone_pattern = re.compile(r'\b([579]\d{7}|3\d{7}|2\d{7})\b')
        
        # Matricule fiscale
        self.mf_pattern = re.compile(r'(MF\s*\d+|M\.F\.?\s*\d+|matricule\s+fiscale?\s*\d+)', re.IGNORECASE)
        
        # Numéro de compte client
        self.account_pattern = re.compile(r'(compte\s*client?\s*\d+|n°\s*compte\s*\d+)', re.IGNORECASE)
        
        # Débit (Mbps, Gbps)
        self.debit_pattern = re.compile(r'(\d+)\s*(Mbps|mbps|Gbps|gbps|ميغا)')

    def normalize(self, text: str) -> str:
        """Normalise le texte tunisien"""
        text = text.lower().strip()
        # Supprimer les répétitions de lettres (ex: "برررشا" → "برشا")
        text = re.sub(r'(.)\1{2,}', r'\1\1', text)
        # Normaliser les espaces
        text = re.sub(r'\s+', ' ', text)
        return text

    def detect_script(self, text: str) -> str:
        """Détecte si le texte est en arabe script ou latin"""
        arabic_chars = len(re.findall(r'[\u0600-\u06FF]', text))
        return 'arabic' if arabic_chars > len(text) * 0.3 else 'latin'

    def extract_entities_b2b(self, text: str) -> list:
        """Extrait les entités spécifiques B2B Tunisie Telecom"""
        entities = []
        text_lower = text.lower()

        # Numéro de ligne
        phones = self.phone_pattern.findall(text)
        for phone in phones:
            entities.append({'type': 'numero_ligne', 'value': phone})

        # Matricule fiscale
        mfs = self.mf_pattern.findall(text)
        for mf in mfs:
            entities.append({'type': 'matricule_fiscale', 'value': mf[0]})

        # Compte client
        accounts = self.account_pattern.findall(text)
        for acc in accounts:
            entities.append({'type': 'compte_client', 'value': acc[0]})

        # Débit demandé
        debits = self.debit_pattern.findall(text)
        for debit in debits:
            entities.append({'type': 'debit_demandé', 'value': f"{debit[0]} {debit[1]}"})

        # Détection type d'offre/service
        offre_keywords = {
            'adsl_pro': ['adsl', 'أدسل', 'ادسل'],
            'fibre_pro': ['fibre', 'فايبر', 'fibra'],
            'box_5g_pro': ['box 5g', '5g pro', 'بوكس 5جي'],
            'fast_link': ['fast link', 'fastlink', 'فاست لينك'],
            'tt_cloud_pbx': ['cloud pbx', 'tt cloud', 'pbx', 'سنترال'],
            'anti_ddos': ['anti ddos', 'antiddos', 'ddos'],
            'smart_lights': ['smart lights', 'smart light', 'إضاءة ذكية'],
            'business_tawa': ['business tawa', 'tawa', 'تاوة'],
            'rapidopro': ['rapidopro', 'رابيدو'],
            'esim_b2b': ['esim', 'e-sim', 'إيسيم'],
            'acs': ['acs', 'أي سي إس'],
        }

        for offre, keywords in offre_keywords.items():
            if any(kw in text_lower for kw in keywords):
                entities.append({'type': 'service', 'value': offre})

        # Détection type d'entreprise
        if any(kw in text_lower for kw in ['pme', 'petite', 'صغيرة', 'sghira']):
            entities.append({'type': 'type_entreprise', 'value': 'PME'})
        elif any(kw in text_lower for kw in ['grande', 'كبيرة', 'kebira', 'corporate']):
            entities.append({'type': 'type_entreprise', 'value': 'Grande Entreprise'})
        elif any(kw in text_lower for kw in ['startup', 'ستارتوب']):
            entities.append({'type': 'type_entreprise', 'value': 'Startup'})

        return entities

    def transliterate_to_latin(self, text: str) -> str:
        """Convertit l'arabe script vers latin (translittération tunisienne)"""
        # Mapping simplifié
        mapping = {
            'ا': 'a', 'ب': 'b', 'ت': 't', 'ث': 'th', 'ج': 'j', 'ح': '7',
            'خ': '5', 'د': 'd', 'ذ': 'dh', 'ر': 'r', 'ز': 'z', 'س': 's',
            'ش': 'ch', 'ص': '9', 'ض': '9\'', 'ط': '6', 'ظ': '6\'', 'ع': '3',
            'غ': '8', 'ف': 'f', 'ق': '9', 'ك': 'k', 'ل': 'l', 'م': 'm',
            'ن': 'n', 'ه': 'h', 'و': 'w', 'ي': 'y', 'ء': '2', 'أ': 'a',
            'إ': 'i', 'آ': 'a', 'ة': 'a', 'ى': 'a', 'ئ': '2', 'ؤ': '2',
            'لا': 'la', 'پ': 'p', 'ڤ': 'v', 'گ': 'g',
        }
        result = ''
        for char in text:
            result += mapping.get(char, char)
        return result