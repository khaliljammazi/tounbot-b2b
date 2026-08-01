-- ============================================================
-- BASE DE DONNEES : tt_chatbot_b2b
-- Pour le chatbot Tunisie Telecom B2B avec RAG et authentification
-- ============================================================

CREATE DATABASE IF NOT EXISTS tt_chatbot_b2b CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE tt_chatbot_b2b;

-- ============================================================
-- TABLE : users (Authentification)
-- ============================================================
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    display_name VARCHAR(100),
    email VARCHAR(100),
    role ENUM('admin', 'user') DEFAULT 'user',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    last_login TIMESTAMP NULL
);

-- ============================================================
-- TABLE : sessions (Gestion des sessions)
-- ============================================================
CREATE TABLE sessions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    token VARCHAR(255) NOT NULL UNIQUE,
    ip_address VARCHAR(45),
    user_agent VARCHAR(255),
    expires_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- ============================================================
-- TABLE : knowledge_base (Donnees RAG - Offres TT)
-- ============================================================
CREATE TABLE knowledge_base (
    id INT AUTO_INCREMENT PRIMARY KEY,
    offer_id VARCHAR(100) NOT NULL UNIQUE,
    title VARCHAR(255) NOT NULL,
    slogan VARCHAR(255),
    category VARCHAR(100) NOT NULL,
    subcategory VARCHAR(100),
    sub_subcategory VARCHAR(100),
    description TEXT,
    advantages TEXT,
    advantages_count INT DEFAULT 0,
    extra_options TEXT,
    url VARCHAR(500),
    content_hash CHAR(64),
    is_active BOOLEAN DEFAULT TRUE,
    source_updated_at TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_category (category),
    INDEX idx_subcategory (subcategory),
    INDEX idx_offer_id (offer_id),
    FULLTEXT INDEX ft_knowledge (title, description)
);

-- ============================================================
-- TABLE : plans (Forfaits tarifes)
-- ============================================================
CREATE TABLE plans (
    id INT AUTO_INCREMENT PRIMARY KEY,
    offer_id VARCHAR(100) NOT NULL,
    offer_title VARCHAR(255) NOT NULL,
    category VARCHAR(100),
    subcategory VARCHAR(100),
    price VARCHAR(50),
    price_value DECIMAL(10,2),
    data_allowance VARCHAR(100),
    data_gb DECIMAL(10,2),
    voice_allowance VARCHAR(100),
    voice_min INT,
    sms_allowance VARCHAR(100),
    details TEXT,
    has_plan BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (offer_id) REFERENCES knowledge_base(offer_id) ON DELETE CASCADE,
    INDEX idx_price (price_value),
    INDEX idx_category (category)
);

-- ============================================================
-- TABLE : feedback_votes (Avis utilisateurs sur offres)
-- ============================================================
CREATE TABLE feedback_votes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    item_id VARCHAR(100) NOT NULL,
    item_type ENUM('offer', 'plan') NOT NULL,
    vote_type ENUM('up', 'down') NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY unique_user_vote (user_id, item_id),
    INDEX idx_item (item_id),
    INDEX idx_vote_type (vote_type)
);

-- ============================================================
-- TABLE : chat_conversations (Historique chatbot)
-- ============================================================
CREATE TABLE chat_conversations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    session_id VARCHAR(100),
    user_message TEXT NOT NULL,
    bot_response TEXT NOT NULL,
    intent_detected VARCHAR(50),
    entities_detected JSON,
    urgency_level ENUM('normale', 'haute', 'critique') DEFAULT 'normale',
    language_detected VARCHAR(10) DEFAULT 'fr',
    suggested_actions JSON,
    escalation_needed BOOLEAN DEFAULT FALSE,
    source_documents JSON,
    response_time_ms INT,
    feedback_rating INT,
    feedback_comment TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_user (user_id),
    INDEX idx_session (session_id),
    INDEX idx_created (created_at)
);

-- ============================================================
-- TABLE : chat_sessions (Sessions de chat)
-- ============================================================
CREATE TABLE chat_sessions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    session_token VARCHAR(255) NOT NULL UNIQUE,
    context_data JSON,
    is_active BOOLEAN DEFAULT TRUE,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ended_at TIMESTAMP NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_token (session_token)
);

-- ============================================================
-- TABLE : faq_entries (FAQ pour le RAG)
-- ============================================================
CREATE TABLE faq_entries (
    id INT AUTO_INCREMENT PRIMARY KEY,
    question VARCHAR(500) NOT NULL,
    answer TEXT NOT NULL,
    category VARCHAR(100),
    keywords JSON,
    view_count INT DEFAULT 0,
    helpful_count INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_category (category),
    FULLTEXT INDEX ft_faq (question, answer)
);

-- Active backend conversation model
CREATE TABLE IF NOT EXISTS conversations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    session_id VARCHAR(100) NOT NULL,
    title VARCHAR(120) DEFAULT 'Nouvelle conversation',
    user_message TEXT,
    bot_response TEXT,
    intent VARCHAR(50),
    entities JSON,
    urgency VARCHAR(20),
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_conversation_user (user_id),
    INDEX idx_conversation_session (session_id)
);

CREATE TABLE IF NOT EXISTS conversation_messages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    conversation_id INT NOT NULL,
    role ENUM('user', 'assistant', 'system') NOT NULL,
    content TEXT NOT NULL,
    metadata JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE,
    INDEX idx_message_conversation (conversation_id, created_at)
);

CREATE TABLE IF NOT EXISTS feedback (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    conversation_id INT NOT NULL,
    feedback_type ENUM('thumbs_up', 'thumbs_down', 'rating', 'report_issue') NOT NULL,
    rating TINYINT NULL,
    comment TEXT,
    metadata JSON,
    pattern_analysis JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE,
    CONSTRAINT chk_feedback_rating CHECK (rating IS NULL OR rating BETWEEN 1 AND 5),
    INDEX idx_feedback_conversation (conversation_id),
    INDEX idx_feedback_created (created_at)
);

CREATE TABLE IF NOT EXISTS message_feedback (
    id INT AUTO_INCREMENT PRIMARY KEY,
    message_id INT NOT NULL,
    user_id INT NOT NULL,
    category ENUM('helpful','incorrect','irrelevant','missing_information',
                  'broken_source','language_problem') NOT NULL,
    rating TINYINT NULL,
    comment TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (message_id) REFERENCES conversation_messages(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY uq_message_feedback_user (message_id, user_id)
);

CREATE TABLE IF NOT EXISTS ingestion_runs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    source VARCHAR(500) NOT NULL,
    status ENUM('queued','running','succeeded','failed') NOT NULL,
    document_count INT DEFAULT 0,
    error_message TEXT,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    finished_at TIMESTAMP NULL
);

CREATE TABLE IF NOT EXISTS scrape_runs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    status ENUM('queued','running','succeeded','failed') NOT NULL,
    discovered_count INT DEFAULT 0,
    scraped_count INT DEFAULT 0,
    output_path VARCHAR(500),
    error_message TEXT,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    finished_at TIMESTAMP NULL
);

CREATE TABLE IF NOT EXISTS evaluation_runs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    status ENUM('queued','running','succeeded','failed') NOT NULL,
    metrics JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    finished_at TIMESTAMP NULL
);

CREATE TABLE IF NOT EXISTS audit_events (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NULL,
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(80),
    resource_id VARCHAR(100),
    request_id VARCHAR(64),
    metadata JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_audit_created (created_at),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

-- ============================================================
-- TABLE : intent_keywords (Mots-cles pour classification)
-- ============================================================
CREATE TABLE intent_keywords (
    id INT AUTO_INCREMENT PRIMARY KEY,
    intent_name VARCHAR(50) NOT NULL,
    keyword VARCHAR(100) NOT NULL,
    language VARCHAR(10) DEFAULT 'fr',
    weight DECIMAL(3,2) DEFAULT 1.00,
    UNIQUE KEY unique_intent_keyword (intent_name, keyword, language)
);

-- ============================================================
-- INSERTIONS : Intent Keywords pour classification dialecte
-- ============================================================
INSERT INTO intent_keywords (intent_name, keyword, language, weight) VALUES
-- Panne Internet
('panne_internet', 'panne', 'fr', 1.0),
('panne_internet', 'coupure', 'fr', 1.0),
('panne_internet', 'marche pas', 'fr', 1.0),
('panne_internet', 'deconnecte', 'fr', 1.0),
('panne_internet', 'ma yemchich', 'tn', 1.0),
('panne_internet', 'قطع', 'ar', 1.0),
('panne_internet', 'مش يمشي', 'tn', 1.0),
('panne_internet', 'ma famesh', 'tn', 1.0),

-- Lenteur
('lenteur_connexion', 'lent', 'fr', 1.0),
('lenteur_connexion', 'bathi', 'tn', 1.0),
('lenteur_connexion', 'بطيء', 'ar', 1.0),
('lenteur_connexion', 'slow', 'fr', 1.0),
('lenteur_connexion', 'ta9ta3', 'tn', 1.0),

-- Devis / Prix
('demande_devis', 'devis', 'fr', 1.0),
('demande_devis', 'prix', 'fr', 1.0),
('demande_devis', 'tarif', 'fr', 1.0),
('demande_devis', 'chhal', 'tn', 1.0),
('demande_devis', 'شحال', 'ar', 1.0),
('demande_devis', 'combien', 'fr', 1.0),
('demande_devis', 'offre', 'fr', 0.8),

-- Facture
('litige_facture', 'facture', 'fr', 1.0),
('litige_facture', 'fatura', 'tn', 1.0),
('litige_facture', 'فاتورة', 'ar', 1.0),
('litige_facture', 'ghalia', 'tn', 1.0),
('litige_facture', 'غالية', 'ar', 1.0),

-- Resiliation
('resiliation', 'resilier', 'fr', 1.0),
('resiliation', 'nefsakh', 'tn', 1.0),
('resiliation', 'نفسخ', 'ar', 1.0),
('resiliation', 'annuler', 'fr', 0.8),

-- Support / Ticket
('ouvrir_ticket', 'ticket', 'fr', 1.0),
('ouvrir_ticket', 'tikit', 'tn', 1.0),
('ouvrir_ticket', 'reclamation', 'fr', 1.0),
('ouvrir_ticket', 'شكوى', 'ar', 1.0),

-- Contact humain
('contact_humain', 'agent', 'fr', 1.0),
('contact_humain', 'conseiller', 'fr', 1.0),
('contact_humain', 'technicien', 'fr', 1.0),
('contact_humain', 'aoun', 'tn', 1.0),
('contact_humain', 'عون', 'ar', 1.0),

-- Modifier offre
('modifier_offre', 'changer', 'fr', 1.0),
('modifier_offre', 'baddel', 'tn', 1.0),
('modifier_offre', 'بدل', 'ar', 1.0),
('modifier_offre', 'nzid', 'tn', 1.0),
('modifier_offre', 'نزيد', 'ar', 1.0),

-- Info service
('info_service', 'fibre', 'fr', 1.0),
('info_service', 'adsl', 'fr', 1.0),
('info_service', 'cloud', 'fr', 1.0),
('info_service', 'pbx', 'fr', 1.0),
('info_service', '5g', 'fr', 1.0),
('info_service', 'vpn', 'fr', 1.0),
('info_service', 'mobile', 'fr', 0.8),
('info_service', 'fixe', 'fr', 0.8);

-- ============================================================
-- INSERTIONS : FAQ
-- ============================================================
INSERT INTO faq_entries (question, answer, category, keywords) VALUES
('Comment souscrire a une offre B2B ?', 
 'La souscription aux offres B2B se fait via : La Direction Marche Entreprises, Les Espaces Entreprises, Les Espaces TT, ou les Agences Commerciales.', 
 'souscription', '["souscrire", "abonnement", "offre", "entreprise"]'),

('Quel est le numero de support Pro ?', 
 'Le support Pro Tunisie Telecom est disponible 24h/24 et 7j/7. Un centre d appels Entreprises est a votre disposition.', 
 'support', '["support", "aide", "pro", "entreprise", "1298"]'),

('Quelle est la duree d engagement des offres ?', 
 'Pack Pro : 12, 24 ou 36 mois | Rapido Pro : 24 mois | Profix : engagement selon forfait | Forfaits mobile : generalement sans engagement ou 12 mois.', 
 'engagement', '["engagement", "duree", "contrat", "mois"]'),

('Comment resilier mon contrat ?', 
 'Contactez la Direction Marche Entreprises ou votre conseiller dedie. Des frais de resiliation anticipee peuvent s appliquer.', 
 'resiliation', '["resilier", "annuler", "contrat", "stop"]'),

('Quels sont les moyens de paiement acceptes ?', 
 'Paiement echelonne sur 12, 24 ou 36 mois | Paiement au comptant | Prelevement automatique | Paiement en ligne via Mon Espace Entreprise.', 
 'paiement', '["paiement", "payer", "facture", "tarif", "prix"]'),

('Comment contacter un conseiller ?', 
 'Direction Marche Entreprises | Espaces Entreprises | Agences Commerciales | Centre d appels Entreprises 24h/24 et 7j/7.', 
 'contact', '["conseiller", "contact", "appeler", "telephone"]');
