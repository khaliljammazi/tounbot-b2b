"""
Processeur pour le dialecte tunisien (latin + arabe script)
"""

import re
import unicodedata


class TunisianDialectProcessor:
    """Traitement du dialecte tunisien pour le chatbot B2B"""

    # Variantes dialectales B2B specifiques Tunisie Telecom
    VARIANTS = {
        'fibre_pro': ['fibre', 'fibra', 'الفايبر', 'فايبر', 'fibre optique', 'fibre pro'],
        'adsl_pro': ['adsl', 'أدسل', 'ادسل', "l'adsl", 'adsl pro'],
        'box_5g_pro': ['box 5g', 'box 5g pro', 'بوكس 5جي', '5g pro'],
        'fast_link': ['fast link', 'fastlink', 'فاست لينك'],
        'tt_cloud_pbx': ['cloud pbx', 'tt cloud', 'pbx', 'سنترال', 'cloudpbx'],
        'anti_ddos': ['anti ddos', 'antiddos', 'ddos', 'حماية'],
        'smart_lights': ['smart lights', 'smart light', 'إضاءة ذكية'],
        'business_tawa': ['business tawa', 'tawa', 'تاوة'],
        'rapidopro': ['rapidopro', 'رابيدو', 'rapido pro'],
        'esim_b2b': ['esim', 'e-sim', 'إيسيم'],
        'acs': ['acs', 'أي سي إس'],
        'vpn_national': ['vpn national', 'vpn', 'في بي ان'],
        'vpn_international': ['vpn international', 'vpn international'],
        'pack_pro': ['pack pro', 'pack', 'باك برو'],
        'profix': ['profix', 'بروفيكس'],
        'optimum_plus': ['optimum plus', 'optimum', 'أوبتيموم'],
        'select_plus': ['select plus', 'select', 'سيليكت'],
        'dim_connect': ['dim connect', 'dim@connect', 'ديم كونيكت'],
        'privilege': ['privilege', 'بريفيليج'],
        'numero_bleu': ['numero bleu', 'numéro bleu', 'نوميرو بلو'],
        'numero_platine': ['numero platine', 'numéro platine', 'نوميرو بلاتين'],
        'one_connect': ['one connect', 'ون كونيكت'],
        'easy_saff': ['easy saff', 'easysaff', 'إيزي ساف'],
        'office_365': ['office 365', 'microsoft 365', 'مايكروسوفت'],
        'cloud_vdc': ['cloud vdc', 'vdc', 'فيدي سي'],
        'housing': ['housing', 'هاوزينغ'],
        'advanced_cloud': ['advanced cloud', 'acs', 'كلود أدفانسد'],
        'smart_energy': ['smart energy', 'إنرجي'],
        'smart_freeze': ['smart freeze', 'فريز'],
        'tt_presse': ['tt presse', 'presse', 'بريس'],
        'suivi_conso': ['suivi conso', 'conso', 'سويفي كونسو'],
        'forfait_partage': ['forfait partage', 'forfait partagé', 'فورفا بارطاج'],
        'entreprise': ['entreprise', 'sharika', 'شركة', 'société', "l'entreprise", 'business'],
        'facture': ['facture', 'fatura', 'فاتورة', 'فاكتورة', 'الفاتورة'],
        'panne': ['panne', 'mochkel', 'مشكل', 'مشكلة', 'قطع', 'ma yemchich'],
        'technicien': ['technicien', 'taknik', 'تكنيسيان', 'تقني'],
        'ticket': ['ticket', 'tikit', 'طيكي', 'تيكي', 'ticket support'],
        'devis': ['devis', 'devis', 'عرض سعر', 'شحال', 'chhal'],
        'reclamation': ['réclamation', 'شكوى', 'reclamation'],
    }

    def __init__(self):
        self._compile_patterns()

    def _compile_patterns(self):
        """Compile les regex pour extraction d'entites"""
        # Numero de ligne (mobile TT : 9xxxxxxx, fixe : 7xxxxxxx ou 3xxxxxxx)
        self.phone_pattern = re.compile(r'\b([579]\d{7}|3\d{7}|2\d{7})\b')
        # Matricule fiscale
        self.mf_pattern = re.compile(r'(MF\s*\d+|M\.F\.?\s*\d+)', re.IGNORECASE)
        # Debit (Mbps, Gbps)
        self.debit_pattern = re.compile(r'(\d+)\s*(Mbps|mbps|Gbps|gbps|ميغا)')

    def normalize(self, text: str) -> str:
        """Normalise le texte tunisien"""
        text = unicodedata.normalize("NFKC", text).lower().strip()
        text = re.sub(r'[\u064b-\u065f\u0670]', '', text)
        text = text.translate(str.maketrans({
            'أ': 'ا', 'إ': 'ا', 'آ': 'ا', 'ى': 'ي', 'ؤ': 'و',
            'ئ': 'ي', 'ة': 'ه', 'ـ': ''
        }))
        # Supprimer les repetitions de lettres
        text = re.sub(r'(.)\1{2,}', r'\1\1', text)
        # Normaliser les espaces
        text = re.sub(r'\s+', ' ', text)
        return text

    def detect_script(self, text: str) -> str:
        """Detecte si le texte est en arabe script ou latin"""
        arabic_chars = len(re.findall(r'[\u0600-\u06FF]', text))
        return 'arabic' if arabic_chars > len(text) * 0.3 else 'latin'

    def extract_entities_b2b(self, text: str) -> list:
        """Extrait les entites specifiques B2B Tunisie Telecom"""
        entities = []
        text_lower = text.lower()

        # Numero de ligne
        phones = self.phone_pattern.findall(text)
        for phone in phones:
            entities.append({'type': 'numero_ligne', 'value': phone})

        # Matricule fiscale
        mfs = self.mf_pattern.findall(text)
        for mf in mfs:
            entities.append({'type': 'matricule_fiscale', 'value': mf[0]})

        # Detection type d'offre/service
        offre_keywords = {
            'fibre_pro': ['fibre', 'فايبر', 'fibra'],
            'adsl_pro': ['adsl', 'أدسل', 'ادسل'],
            'box_5g_pro': ['box 5g', '5g pro', 'بوكس 5جي'],
            'fast_link': ['fast link', 'fastlink', 'فاست لينك'],
            'tt_cloud_pbx': ['cloud pbx', 'pbx', 'سنترال'],
            'business_tawa': ['business tawa', 'tawa', 'تاوة'],
            'rapidopro': ['rapidopro', 'رابيدو'],
            'anti_ddos': ['anti ddos', 'ddos'],
            'smart_lights': ['smart lights'],
            'vpn_national': ['vpn national'],
            'vpn_international': ['vpn international'],
            'pack_pro': ['pack pro'],
            'profix': ['profix'],
            'optimum_plus': ['optimum plus'],
            'select_plus': ['select plus'],
            'dim_connect': ['dim connect', 'dim@connect'],
            'privilege': ['privilege'],
            'numero_bleu': ['numero bleu', 'numéro bleu'],
            'numero_platine': ['numero platine', 'numéro platine'],
            'one_connect': ['one connect'],
            'easy_saff': ['easy saff'],
            'office_365': ['office 365', 'microsoft 365'],
            'cloud_vdc': ['cloud vdc'],
            'housing': ['housing'],
            'advanced_cloud': ['advanced cloud', 'acs'],
            'smart_energy': ['smart energy'],
            'smart_freeze': ['smart freeze'],
            'tt_presse': ['tt presse'],
            'suivi_conso': ['suivi conso'],
            'forfait_partage': ['forfait partage', 'forfait partagé'],
        }

        for offre, keywords in offre_keywords.items():
            if any(kw in text_lower for kw in keywords):
                entities.append({'type': 'service', 'value': offre})

        # Detection type d'entreprise
        if any(kw in text_lower for kw in ['pme', 'petite', 'صغيرة', 'sghira']):
            entities.append({'type': 'type_entreprise', 'value': 'PME'})
        elif any(kw in text_lower for kw in ['grande', 'كبيرة', 'kebira', 'corporate']):
            entities.append({'type': 'type_entreprise', 'value': 'Grande Entreprise'})
        elif any(kw in text_lower for kw in ['startup', 'ستارتوب']):
            entities.append({'type': 'type_entreprise', 'value': 'Startup'})

        return entities

    def transliterate_to_latin(self, text: str) -> str:
        """Convertit l'arabe script vers latin (translitteration tunisienne)"""
        mapping = {
            'ا': 'a', 'ب': 'b', 'ت': 't', 'ث': 'th', 'ج': 'j', 'ح': '7',
            'خ': '5', 'د': 'd', 'ذ': 'dh', 'ر': 'r', 'ز': 'z', 'س': 's',
            'ش': 'ch', 'ص': '9', 'ض': "9'", 'ط': '6', 'ظ': "6'", 'ع': '3',
            'غ': '8', 'ف': 'f', 'ق': '9', 'ك': 'k', 'ل': 'l', 'م': 'm',
            'ن': 'n', 'ه': 'h', 'و': 'w', 'ي': 'y', 'ء': '2', 'أ': 'a',
            'إ': 'i', 'آ': 'a', 'ة': 'a', 'ى': 'a', 'ئ': '2', 'ؤ': '2',
            'لا': 'la', 'پ': 'p', 'ڤ': 'v', 'گ': 'g',
        }
        result = ''
        for char in text:
            result += mapping.get(char, char)
        return result
