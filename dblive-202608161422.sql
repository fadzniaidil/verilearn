--
-- PostgreSQL database dump
--

\restrict RelIM4ncnAAdn7dMhMX08d4tst9o2pqqc0EDX3VJyH94uQHruhI0FBGh7dzrhPV

-- Dumped from database version 16.15 (Homebrew)
-- Dumped by pg_dump version 18.3

-- Started on 2026-08-16 14:22:55 +08

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

DROP DATABASE hitl_svf;
--
-- TOC entry 4333 (class 1262 OID 17592)
-- Name: hitl_svf; Type: DATABASE; Schema: -; Owner: -
--

CREATE DATABASE hitl_svf WITH TEMPLATE = template0 ENCODING = 'UTF8' LOCALE_PROVIDER = libc LOCALE = 'en_US.UTF-8';


\unrestrict RelIM4ncnAAdn7dMhMX08d4tst9o2pqqc0EDX3VJyH94uQHruhI0FBGh7dzrhPV
\connect hitl_svf
\restrict RelIM4ncnAAdn7dMhMX08d4tst9o2pqqc0EDX3VJyH94uQHruhI0FBGh7dzrhPV

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- TOC entry 2 (class 3079 OID 130066)
-- Name: pgcrypto; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS pgcrypto WITH SCHEMA public;


--
-- TOC entry 4334 (class 0 OID 0)
-- Dependencies: 2
-- Name: EXTENSION pgcrypto; Type: COMMENT; Schema: -; Owner: -
--

COMMENT ON EXTENSION pgcrypto IS 'cryptographic functions';


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- TOC entry 238 (class 1259 OID 130103)
-- Name: ai_provider_settings; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.ai_provider_settings (
    id text DEFAULT 'default'::text NOT NULL,
    provider text NOT NULL,
    model text NOT NULL,
    enabled boolean DEFAULT false NOT NULL,
    encrypted_api_key bytea,
    updated_by_user_id text,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT ai_provider_settings_id_check CHECK ((id = 'default'::text)),
    CONSTRAINT ai_provider_settings_provider_check CHECK ((provider = ANY (ARRAY['openai'::text, 'anthropic'::text])))
);


--
-- TOC entry 220 (class 1259 OID 17662)
-- Name: audit_events; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.audit_events (
    id text NOT NULL,
    actor_user_id text,
    entity_type text NOT NULL,
    entity_id text NOT NULL,
    action text NOT NULL,
    details_json jsonb DEFAULT '{}'::jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- TOC entry 222 (class 1259 OID 17702)
-- Name: citations; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.citations (
    id text NOT NULL,
    parsed_document_id text NOT NULL,
    thesis_version_id text NOT NULL,
    raw_text text NOT NULL,
    normalized_text text NOT NULL,
    context_text text NOT NULL,
    paragraph_index integer NOT NULL,
    character_start integer,
    character_end integer,
    extraction_confidence numeric(4,3) NOT NULL,
    uncertainty_flags jsonb DEFAULT '[]'::jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT citations_character_end_nonneg CHECK (((character_end IS NULL) OR (character_end >= 0))),
    CONSTRAINT citations_character_range_order CHECK (((character_start IS NULL) OR (character_end IS NULL) OR (character_end >= character_start))),
    CONSTRAINT citations_character_start_nonneg CHECK (((character_start IS NULL) OR (character_start >= 0))),
    CONSTRAINT citations_extraction_confidence_range CHECK (((extraction_confidence >= (0)::numeric) AND (extraction_confidence <= (1)::numeric))),
    CONSTRAINT citations_paragraph_index_nonneg CHECK ((paragraph_index >= 0))
);


--
-- TOC entry 235 (class 1259 OID 129976)
-- Name: claim_analysis_runs; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.claim_analysis_runs (
    id text NOT NULL,
    parsed_document_id text NOT NULL,
    thesis_version_id text NOT NULL,
    analyzer_name text NOT NULL,
    analyzer_version text NOT NULL,
    status text NOT NULL,
    claim_count integer DEFAULT 0 NOT NULL,
    supported_count integer DEFAULT 0 NOT NULL,
    review_required_count integer DEFAULT 0 NOT NULL,
    uncertainty_flags jsonb DEFAULT '[]'::jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT claim_analysis_runs_claim_count_check CHECK ((claim_count >= 0)),
    CONSTRAINT claim_analysis_runs_review_required_count_check CHECK ((review_required_count >= 0)),
    CONSTRAINT claim_analysis_runs_status_check CHECK ((status = ANY (ARRAY['completed'::text, 'completed_with_uncertainty'::text, 'failed'::text]))),
    CONSTRAINT claim_analysis_runs_supported_count_check CHECK ((supported_count >= 0))
);


--
-- TOC entry 237 (class 1259 OID 130035)
-- Name: claim_evidence_results; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.claim_evidence_results (
    id text NOT NULL,
    claim_id text NOT NULL,
    citation_id text,
    reference_id text,
    alignment_score double precision NOT NULL,
    support_status text NOT NULL,
    factuality_status text NOT NULL,
    verification_status text,
    verification_confidence double precision,
    explanation text NOT NULL,
    evidence_json jsonb DEFAULT '{}'::jsonb NOT NULL,
    uncertainty_flags jsonb DEFAULT '[]'::jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT claim_evidence_results_alignment_score_check CHECK (((alignment_score >= (0)::double precision) AND (alignment_score <= (1)::double precision))),
    CONSTRAINT claim_evidence_results_factuality_status_check CHECK ((factuality_status = ANY (ARRAY['corroborated'::text, 'uncertain'::text, 'conflicting'::text, 'not_checked'::text]))),
    CONSTRAINT claim_evidence_results_support_status_check CHECK ((support_status = ANY (ARRAY['supported'::text, 'partially_supported'::text, 'unsupported'::text, 'unverified'::text]))),
    CONSTRAINT claim_evidence_results_verification_confidence_check CHECK (((verification_confidence IS NULL) OR ((verification_confidence >= (0)::double precision) AND (verification_confidence <= (1)::double precision))))
);


--
-- TOC entry 236 (class 1259 OID 130003)
-- Name: claims; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.claims (
    id text NOT NULL,
    claim_analysis_run_id text NOT NULL,
    parsed_document_id text NOT NULL,
    thesis_version_id text NOT NULL,
    claim_text text NOT NULL,
    paragraph_index integer NOT NULL,
    sentence_index integer NOT NULL,
    claim_type text NOT NULL,
    extraction_confidence double precision NOT NULL,
    logical_consistency_status text NOT NULL,
    argument_strength double precision NOT NULL,
    uncertainty_flags jsonb DEFAULT '[]'::jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT claims_argument_strength_check CHECK (((argument_strength >= (0)::double precision) AND (argument_strength <= (1)::double precision))),
    CONSTRAINT claims_claim_type_check CHECK ((claim_type = ANY (ARRAY['factual'::text, 'quantitative'::text, 'causal'::text, 'comparative'::text]))),
    CONSTRAINT claims_extraction_confidence_check CHECK (((extraction_confidence >= (0)::double precision) AND (extraction_confidence <= (1)::double precision))),
    CONSTRAINT claims_logical_consistency_status_check CHECK ((logical_consistency_status = ANY (ARRAY['consistent'::text, 'possible_conflict'::text, 'not_assessed'::text]))),
    CONSTRAINT claims_paragraph_index_check CHECK ((paragraph_index >= 0)),
    CONSTRAINT claims_sentence_index_check CHECK ((sentence_index >= 0))
);


--
-- TOC entry 224 (class 1259 OID 17747)
-- Name: crossref_lookup_cache; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.crossref_lookup_cache (
    id text NOT NULL,
    lookup_key text NOT NULL,
    lookup_type text NOT NULL,
    request_url text NOT NULL,
    status_code integer,
    response_json jsonb DEFAULT '{}'::jsonb NOT NULL,
    error_message text,
    first_seen_at timestamp with time zone DEFAULT now() NOT NULL,
    last_seen_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT crossref_lookup_cache_lookup_type_check CHECK ((lookup_type = ANY (ARRAY['doi'::text, 'bibliographic'::text]))),
    CONSTRAINT crossref_lookup_cache_status_code_range CHECK (((status_code IS NULL) OR ((status_code >= 100) AND (status_code <= 599))))
);


--
-- TOC entry 223 (class 1259 OID 17724)
-- Name: document_references; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.document_references (
    id text NOT NULL,
    parsed_document_id text NOT NULL,
    thesis_version_id text NOT NULL,
    raw_text text NOT NULL,
    title text,
    authors_text text,
    publication_year integer,
    doi text,
    bibliography_index integer NOT NULL,
    extraction_confidence numeric(4,3) NOT NULL,
    uncertainty_flags jsonb DEFAULT '[]'::jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT document_references_bibliography_index_nonneg CHECK ((bibliography_index >= 0)),
    CONSTRAINT document_references_extraction_confidence_range CHECK (((extraction_confidence >= (0)::numeric) AND (extraction_confidence <= (1)::numeric))),
    CONSTRAINT document_references_publication_year_range CHECK (((publication_year IS NULL) OR ((publication_year >= 1400) AND (publication_year <= 2100))))
);


--
-- TOC entry 229 (class 1259 OID 17886)
-- Name: expert_decisions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.expert_decisions (
    id text NOT NULL,
    review_queue_item_id text NOT NULL,
    submission_id text NOT NULL,
    risk_assessment_id text NOT NULL,
    supervisor_id text,
    decision_type text NOT NULL,
    comments text NOT NULL,
    overrides_routing boolean DEFAULT false NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT expert_decisions_decision_type_check CHECK ((decision_type = ANY (ARRAY['approve'::text, 'reject'::text, 'revision_required'::text])))
);


--
-- TOC entry 234 (class 1259 OID 129952)
-- Name: learning_policy_applications; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.learning_policy_applications (
    id text NOT NULL,
    risk_assessment_id text NOT NULL,
    supervisor_id text,
    policy_version text NOT NULL,
    decision_sample_count integer NOT NULL,
    adverse_decision_count integer NOT NULL,
    adverse_rate double precision NOT NULL,
    original_priority text NOT NULL,
    applied_priority text NOT NULL,
    evidence_cutoff timestamp with time zone,
    explanation text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT learning_policy_applications_adverse_rate_check CHECK (((adverse_rate >= (0)::double precision) AND (adverse_rate <= (1)::double precision))),
    CONSTRAINT learning_policy_applications_check CHECK (((adverse_decision_count >= 0) AND (adverse_decision_count <= decision_sample_count))),
    CONSTRAINT learning_policy_applications_decision_sample_count_check CHECK ((decision_sample_count >= 0))
);


--
-- TOC entry 233 (class 1259 OID 129933)
-- Name: navigation_items; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.navigation_items (
    id uuid NOT NULL,
    label character varying(80) NOT NULL,
    route character varying(120) NOT NULL,
    page_key character varying(80) NOT NULL,
    icon character varying(40) DEFAULT 'circle'::character varying NOT NULL,
    permission character varying(120),
    allowed_roles text[] DEFAULT ARRAY[]::text[] NOT NULL,
    sort_order integer DEFAULT 0 NOT NULL,
    is_active boolean DEFAULT true NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT navigation_items_page_key_check CHECK (((page_key)::text ~ '^[a-z][a-z0-9_-]*$'::text)),
    CONSTRAINT navigation_items_route_check CHECK (((route)::text ~ '^/[a-z0-9][a-z0-9/-]*$'::text)),
    CONSTRAINT navigation_items_sort_order_check CHECK ((sort_order >= 0))
);


--
-- TOC entry 221 (class 1259 OID 17680)
-- Name: parsed_documents; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.parsed_documents (
    id text NOT NULL,
    thesis_version_id text NOT NULL,
    parser_name text NOT NULL,
    parser_version text NOT NULL,
    source_format text NOT NULL,
    status text NOT NULL,
    extracted_text text DEFAULT ''::text NOT NULL,
    paragraph_count integer DEFAULT 0 NOT NULL,
    citation_count integer DEFAULT 0 NOT NULL,
    reference_count integer DEFAULT 0 NOT NULL,
    uncertainty_flags jsonb DEFAULT '[]'::jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT parsed_documents_citation_count_nonneg CHECK ((citation_count >= 0)),
    CONSTRAINT parsed_documents_paragraph_count_nonneg CHECK ((paragraph_count >= 0)),
    CONSTRAINT parsed_documents_reference_count_nonneg CHECK ((reference_count >= 0)),
    CONSTRAINT parsed_documents_status_check CHECK ((status = ANY (ARRAY['parsed'::text, 'needs_review'::text, 'failed'::text])))
);


--
-- TOC entry 232 (class 1259 OID 17996)
-- Name: reference_crawler_papers; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.reference_crawler_papers (
    id text NOT NULL,
    doi text,
    title text NOT NULL,
    authors_json jsonb DEFAULT '[]'::jsonb NOT NULL,
    journal_conference text,
    publication_year integer,
    pdf_url text,
    file_path text,
    file_size_bytes bigint,
    source_db text NOT NULL,
    quartile_index text,
    downloaded_at timestamp with time zone,
    first_seen_at timestamp with time zone DEFAULT now() NOT NULL,
    last_seen_at timestamp with time zone DEFAULT now() NOT NULL,
    oa_status text,
    license text,
    landing_page_url text,
    evidence_json jsonb DEFAULT '{}'::jsonb NOT NULL,
    CONSTRAINT reference_crawler_papers_file_size_nonneg CHECK (((file_size_bytes IS NULL) OR (file_size_bytes >= 0))),
    CONSTRAINT reference_crawler_papers_publication_year_range CHECK (((publication_year IS NULL) OR ((publication_year >= 1400) AND (publication_year <= 2100))))
);


--
-- TOC entry 225 (class 1259 OID 17761)
-- Name: reference_verifications; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.reference_verifications (
    id text NOT NULL,
    reference_id text NOT NULL,
    parsed_document_id text NOT NULL,
    thesis_version_id text NOT NULL,
    source text NOT NULL,
    lookup_cache_id text,
    status text NOT NULL,
    matched_doi text,
    matched_title text,
    matched_authors_text text,
    matched_publication_year integer,
    matched_venue text,
    confidence numeric(4,3) NOT NULL,
    match_explanation text NOT NULL,
    uncertainty_flags jsonb DEFAULT '[]'::jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    evidence_json jsonb DEFAULT '{}'::jsonb NOT NULL,
    CONSTRAINT reference_verifications_confidence_range CHECK (((confidence >= (0)::numeric) AND (confidence <= (1)::numeric))),
    CONSTRAINT reference_verifications_matched_publication_year_range CHECK (((matched_publication_year IS NULL) OR ((matched_publication_year >= 1400) AND (matched_publication_year <= 2100)))),
    CONSTRAINT reference_verifications_source_check CHECK ((source = 'crossref'::text)),
    CONSTRAINT reference_verifications_status_check CHECK ((status = ANY (ARRAY['verified'::text, 'not_found'::text, 'uncertain'::text, 'conflict'::text, 'lookup_failed'::text])))
);


--
-- TOC entry 242 (class 1259 OID 130189)
-- Name: research_library_content_versions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.research_library_content_versions (
    id text NOT NULL,
    research_library_paper_id text NOT NULL,
    version_number integer NOT NULL,
    source_sha256 text,
    source_size_bytes bigint,
    source_copy_path text,
    markdown_path text,
    extraction_status text NOT NULL,
    parser_engine text,
    parser_warnings jsonb DEFAULT '[]'::jsonb NOT NULL,
    extraction_error text,
    created_by_user_id text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT research_library_content_versions_extraction_status_check CHECK ((extraction_status = ANY (ARRAY['completed'::text, 'failed'::text]))),
    CONSTRAINT research_library_content_versions_source_size_bytes_check CHECK (((source_size_bytes IS NULL) OR (source_size_bytes >= 0))),
    CONSTRAINT research_library_content_versions_version_number_check CHECK ((version_number > 0))
);


--
-- TOC entry 239 (class 1259 OID 130120)
-- Name: research_library_papers; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.research_library_papers (
    id text NOT NULL,
    normalized_doi text,
    title text NOT NULL,
    authors_json jsonb DEFAULT '[]'::jsonb NOT NULL,
    journal_conference text,
    publication_year integer,
    oa_status text,
    license text,
    landing_page_url text,
    pdf_url text,
    file_path text,
    ingestion_status text NOT NULL,
    review_status text DEFAULT 'unreviewed'::text NOT NULL,
    ingested_by_user_id text NOT NULL,
    source_evidence_json jsonb DEFAULT '{}'::jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT research_library_papers_ingestion_status_check CHECK ((ingestion_status = ANY (ARRAY['ready'::text, 'needs_review'::text]))),
    CONSTRAINT research_library_papers_review_status_check CHECK ((review_status = ANY (ARRAY['unreviewed'::text, 'approved'::text, 'rejected'::text])))
);


--
-- TOC entry 241 (class 1259 OID 130163)
-- Name: research_library_reference_links; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.research_library_reference_links (
    id text NOT NULL,
    research_library_paper_id text NOT NULL,
    reference_id text NOT NULL,
    match_method text NOT NULL,
    match_confidence double precision NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT research_library_reference_links_match_confidence_check CHECK (((match_confidence >= (0)::double precision) AND (match_confidence <= (1)::double precision))),
    CONSTRAINT research_library_reference_links_match_method_check CHECK ((match_method = 'exact_doi'::text))
);


--
-- TOC entry 240 (class 1259 OID 130141)
-- Name: research_library_sources; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.research_library_sources (
    id text NOT NULL,
    research_library_paper_id text NOT NULL,
    crawler_paper_id text NOT NULL,
    source_db text NOT NULL,
    evidence_snapshot_json jsonb DEFAULT '{}'::jsonb NOT NULL,
    linked_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- TOC entry 228 (class 1259 OID 17855)
-- Name: review_queue_items; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.review_queue_items (
    id text NOT NULL,
    submission_id text NOT NULL,
    parsed_document_id text NOT NULL,
    risk_assessment_id text NOT NULL,
    status text NOT NULL,
    priority text NOT NULL,
    reason text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT review_queue_items_priority_check CHECK ((priority = ANY (ARRAY['normal'::text, 'high'::text]))),
    CONSTRAINT review_queue_items_status_check CHECK ((status = ANY (ARRAY['pending'::text, 'in_review'::text, 'decided'::text])))
);


--
-- TOC entry 227 (class 1259 OID 17824)
-- Name: risk_assessments; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.risk_assessments (
    id text NOT NULL,
    rubric_score_id text NOT NULL,
    parsed_document_id text NOT NULL,
    thesis_version_id text NOT NULL,
    risk_level text NOT NULL,
    confidence numeric(4,3) NOT NULL,
    routing_decision text NOT NULL,
    priority text NOT NULL,
    explanation text NOT NULL,
    uncertainty_flags jsonb DEFAULT '[]'::jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT risk_assessments_confidence_range CHECK (((confidence >= (0)::numeric) AND (confidence <= (1)::numeric))),
    CONSTRAINT risk_assessments_priority_check CHECK ((priority = ANY (ARRAY['normal'::text, 'high'::text]))),
    CONSTRAINT risk_assessments_risk_level_check CHECK ((risk_level = ANY (ARRAY['low'::text, 'medium'::text, 'high'::text]))),
    CONSTRAINT risk_assessments_routing_decision_check CHECK ((routing_decision = ANY (ARRAY['auto_approved'::text, 'human_review_required'::text])))
);


--
-- TOC entry 226 (class 1259 OID 17797)
-- Name: rubric_scores; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.rubric_scores (
    id text NOT NULL,
    parsed_document_id text NOT NULL,
    thesis_version_id text NOT NULL,
    existence_score integer NOT NULL,
    credibility_score integer NOT NULL,
    relevance_score integer NOT NULL,
    accuracy_score integer NOT NULL,
    total_score integer NOT NULL,
    explanation_json jsonb DEFAULT '{}'::jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT rubric_scores_accuracy_score_check CHECK (((accuracy_score >= 0) AND (accuracy_score <= 5))),
    CONSTRAINT rubric_scores_credibility_score_check CHECK (((credibility_score >= 0) AND (credibility_score <= 5))),
    CONSTRAINT rubric_scores_existence_score_check CHECK (((existence_score >= 0) AND (existence_score <= 5))),
    CONSTRAINT rubric_scores_relevance_score_check CHECK (((relevance_score >= 0) AND (relevance_score <= 5))),
    CONSTRAINT rubric_scores_total_matches_criteria CHECK ((total_score = (((existence_score + credibility_score) + relevance_score) + accuracy_score))),
    CONSTRAINT rubric_scores_total_score_check CHECK (((total_score >= 0) AND (total_score <= 20)))
);


--
-- TOC entry 216 (class 1259 OID 17593)
-- Name: schema_migrations; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.schema_migrations (
    version text NOT NULL,
    applied_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- TOC entry 230 (class 1259 OID 17921)
-- Name: student_feedback; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.student_feedback (
    id text NOT NULL,
    student_id text NOT NULL,
    submission_id text NOT NULL,
    expert_decision_id text,
    risk_assessment_id text,
    decision_status text NOT NULL,
    summary text NOT NULL,
    issues_json jsonb DEFAULT '[]'::jsonb NOT NULL,
    revision_suggestions_json jsonb DEFAULT '[]'::jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT student_feedback_decision_status_check CHECK ((decision_status = ANY (ARRAY['approved'::text, 'rejected'::text, 'revision_required'::text])))
);


--
-- TOC entry 231 (class 1259 OID 17959)
-- Name: student_supervisor_assignments; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.student_supervisor_assignments (
    id text NOT NULL,
    student_id text NOT NULL,
    supervisor_id text NOT NULL,
    assigned_by_user_id text,
    is_active boolean DEFAULT true NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- TOC entry 218 (class 1259 OID 17615)
-- Name: submissions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.submissions (
    id text NOT NULL,
    student_id text NOT NULL,
    supervisor_id text,
    title text NOT NULL,
    programme text,
    status text NOT NULL,
    current_version_id text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT submissions_status_check CHECK ((status = ANY (ARRAY['draft'::text, 'uploaded'::text, 'analyzing'::text, 'review_required'::text, 'approved'::text, 'rejected'::text, 'revision_required'::text])))
);


--
-- TOC entry 219 (class 1259 OID 17639)
-- Name: thesis_versions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.thesis_versions (
    id text NOT NULL,
    submission_id text NOT NULL,
    version_number integer NOT NULL,
    original_filename text NOT NULL,
    file_path text NOT NULL,
    file_mime_type text,
    file_size_bytes integer,
    upload_status text NOT NULL,
    uploaded_at timestamp with time zone DEFAULT now() NOT NULL,
    created_by text,
    markdown_path text,
    markdown_status text DEFAULT 'pending'::text NOT NULL,
    markdown_error text,
    markdown_engine text,
    markdown_warnings jsonb DEFAULT '[]'::jsonb NOT NULL,
    CONSTRAINT thesis_versions_file_size_nonneg CHECK (((file_size_bytes IS NULL) OR (file_size_bytes >= 0))),
    CONSTRAINT thesis_versions_markdown_status_check CHECK ((markdown_status = ANY (ARRAY['pending'::text, 'converted'::text, 'failed'::text]))),
    CONSTRAINT thesis_versions_upload_status_check CHECK ((upload_status = ANY (ARRAY['uploaded'::text, 'failed'::text, 'processing'::text]))),
    CONSTRAINT thesis_versions_version_number_positive CHECK ((version_number >= 1))
);


--
-- TOC entry 217 (class 1259 OID 17601)
-- Name: users; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.users (
    id text NOT NULL,
    name text NOT NULL,
    email text NOT NULL,
    role text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    username text NOT NULL,
    password_hash text NOT NULL,
    CONSTRAINT users_role_check CHECK ((role = ANY (ARRAY['student'::text, 'supervisor'::text, 'admin'::text, 'examiner'::text, 'programme_coordinator'::text])))
);


--
-- TOC entry 4323 (class 0 OID 130103)
-- Dependencies: 238
-- Data for Name: ai_provider_settings; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.ai_provider_settings VALUES ('default', 'openai', 'gpt-5-mini', false, NULL, NULL, '2026-08-16 03:10:37.321531+08');


--
-- TOC entry 4305 (class 0 OID 17662)
-- Dependencies: 220
-- Data for Name: audit_events; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- TOC entry 4307 (class 0 OID 17702)
-- Dependencies: 222
-- Data for Name: citations; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- TOC entry 4320 (class 0 OID 129976)
-- Dependencies: 235
-- Data for Name: claim_analysis_runs; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- TOC entry 4322 (class 0 OID 130035)
-- Dependencies: 237
-- Data for Name: claim_evidence_results; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- TOC entry 4321 (class 0 OID 130003)
-- Dependencies: 236
-- Data for Name: claims; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- TOC entry 4309 (class 0 OID 17747)
-- Dependencies: 224
-- Data for Name: crossref_lookup_cache; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- TOC entry 4308 (class 0 OID 17724)
-- Dependencies: 223
-- Data for Name: document_references; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- TOC entry 4314 (class 0 OID 17886)
-- Dependencies: 229
-- Data for Name: expert_decisions; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- TOC entry 4319 (class 0 OID 129952)
-- Dependencies: 234
-- Data for Name: learning_policy_applications; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- TOC entry 4318 (class 0 OID 129933)
-- Dependencies: 233
-- Data for Name: navigation_items; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.navigation_items VALUES ('10000000-0000-0000-0000-000000000001', 'Dashboard', '/dashboard', 'dashboard', 'dashboard', 'dashboard:view', '{student,supervisor,admin,examiner,programme_coordinator}', 10, true, '2026-08-16 03:10:37.321531+08', '2026-08-16 03:10:37.321531+08');
INSERT INTO public.navigation_items VALUES ('10000000-0000-0000-0000-000000000002', 'Student workspace', '/student', 'student', 'document', 'submission:create', '{student}', 20, true, '2026-08-16 03:10:37.321531+08', '2026-08-16 03:10:37.321531+08');
INSERT INTO public.navigation_items VALUES ('10000000-0000-0000-0000-000000000003', 'Supervisor review', '/supervisor', 'supervisor', 'review', 'review_queue:view', '{supervisor}', 30, true, '2026-08-16 03:10:37.321531+08', '2026-08-16 03:10:37.321531+08');
INSERT INTO public.navigation_items VALUES ('10000000-0000-0000-0000-000000000004', 'Administration', '/admin', 'admin', 'users', 'users:manage', '{admin}', 40, true, '2026-08-16 03:10:37.321531+08', '2026-08-16 03:10:37.321531+08');
INSERT INTO public.navigation_items VALUES ('10000000-0000-0000-0000-000000000005', 'Menu management', '/admin/menus', 'menu-management', 'menu', 'settings:manage', '{admin}', 50, true, '2026-08-16 03:10:37.321531+08', '2026-08-16 03:10:37.321531+08');
INSERT INTO public.navigation_items VALUES ('10000000-0000-0000-0000-000000000006', 'Examiner review', '/examiner', 'examiner', 'rubric', 'rubric:view', '{examiner}', 60, true, '2026-08-16 03:10:37.321531+08', '2026-08-16 03:10:37.321531+08');
INSERT INTO public.navigation_items VALUES ('10000000-0000-0000-0000-000000000007', 'Programme reports', '/coordinator', 'coordinator', 'report', 'reports:view', '{programme_coordinator}', 70, true, '2026-08-16 03:10:37.321531+08', '2026-08-16 03:10:37.321531+08');
INSERT INTO public.navigation_items VALUES ('10000000-0000-0000-0000-000000000008', 'Research papers', '/research-papers', 'research-papers', 'document', 'research_library:view', '{supervisor,admin}', 35, true, '2026-08-16 03:18:43.584358+08', '2026-08-16 03:18:43.584358+08');


--
-- TOC entry 4306 (class 0 OID 17680)
-- Dependencies: 221
-- Data for Name: parsed_documents; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- TOC entry 4317 (class 0 OID 17996)
-- Dependencies: 232
-- Data for Name: reference_crawler_papers; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- TOC entry 4310 (class 0 OID 17761)
-- Dependencies: 225
-- Data for Name: reference_verifications; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- TOC entry 4327 (class 0 OID 130189)
-- Dependencies: 242
-- Data for Name: research_library_content_versions; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- TOC entry 4324 (class 0 OID 130120)
-- Dependencies: 239
-- Data for Name: research_library_papers; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- TOC entry 4326 (class 0 OID 130163)
-- Dependencies: 241
-- Data for Name: research_library_reference_links; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- TOC entry 4325 (class 0 OID 130141)
-- Dependencies: 240
-- Data for Name: research_library_sources; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- TOC entry 4313 (class 0 OID 17855)
-- Dependencies: 228
-- Data for Name: review_queue_items; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- TOC entry 4312 (class 0 OID 17824)
-- Dependencies: 227
-- Data for Name: risk_assessments; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- TOC entry 4311 (class 0 OID 17797)
-- Dependencies: 226
-- Data for Name: rubric_scores; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- TOC entry 4301 (class 0 OID 17593)
-- Dependencies: 216
-- Data for Name: schema_migrations; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.schema_migrations VALUES ('001_initial_schema.sql', '2026-08-14 20:05:54.103557+08');
INSERT INTO public.schema_migrations VALUES ('002_parsing_schema.sql', '2026-08-14 20:05:54.103557+08');
INSERT INTO public.schema_migrations VALUES ('003_reference_verification.sql', '2026-08-14 20:05:54.103557+08');
INSERT INTO public.schema_migrations VALUES ('004_scoring_routing.sql', '2026-08-14 20:05:54.103557+08');
INSERT INTO public.schema_migrations VALUES ('005_hil_review.sql', '2026-08-14 20:05:54.103557+08');
INSERT INTO public.schema_migrations VALUES ('006_student_feedback.sql', '2026-08-14 20:05:54.103557+08');
INSERT INTO public.schema_migrations VALUES ('007_role_access.sql', '2026-08-14 20:05:54.103557+08');
INSERT INTO public.schema_migrations VALUES ('008_user_credentials.sql', '2026-08-14 20:05:54.103557+08');
INSERT INTO public.schema_migrations VALUES ('009_student_supervisor_assignments.sql', '2026-08-14 20:05:54.103557+08');
INSERT INTO public.schema_migrations VALUES ('010_demo_email_domains.sql', '2026-08-14 20:05:54.103557+08');
INSERT INTO public.schema_migrations VALUES ('011_thesis_markdown_artifacts.sql', '2026-08-14 20:05:54.103557+08');
INSERT INTO public.schema_migrations VALUES ('012_markdown_parser_engine.sql', '2026-08-14 20:05:54.103557+08');
INSERT INTO public.schema_migrations VALUES ('013_reference_verification_evidence.sql', '2026-08-14 20:05:54.103557+08');
INSERT INTO public.schema_migrations VALUES ('014_reference_crawler_papers.sql', '2026-08-14 20:05:54.103557+08');
INSERT INTO public.schema_migrations VALUES ('015_reference_crawler_open_access_metadata.sql', '2026-08-14 20:05:54.103557+08');
INSERT INTO public.schema_migrations VALUES ('016_data_integrity_constraints.sql', '2026-08-14 20:27:46.33998+08');
INSERT INTO public.schema_migrations VALUES ('017_navigation_items.sql', '2026-08-16 03:10:37.321531+08');
INSERT INTO public.schema_migrations VALUES ('018_learning_policy_applications.sql', '2026-08-16 03:10:37.321531+08');
INSERT INTO public.schema_migrations VALUES ('019_claim_analysis.sql', '2026-08-16 03:10:37.321531+08');
INSERT INTO public.schema_migrations VALUES ('020_ai_provider_settings.sql', '2026-08-16 03:10:37.321531+08');
INSERT INTO public.schema_migrations VALUES ('020_research_library.sql', '2026-08-16 03:10:37.321531+08');
INSERT INTO public.schema_migrations VALUES ('021_reconcile_research_library_schema.sql', '2026-08-16 03:10:37.321531+08');
INSERT INTO public.schema_migrations VALUES ('022_research_library_content.sql', '2026-08-16 03:10:37.321531+08');
INSERT INTO public.schema_migrations VALUES ('023_ai_provider_settings.sql', '2026-08-16 03:11:39.819947+08');
INSERT INTO public.schema_migrations VALUES ('023_research_papers_navigation.sql', '2026-08-16 03:18:43.584358+08');


--
-- TOC entry 4315 (class 0 OID 17921)
-- Dependencies: 230
-- Data for Name: student_feedback; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- TOC entry 4316 (class 0 OID 17959)
-- Dependencies: 231
-- Data for Name: student_supervisor_assignments; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.student_supervisor_assignments VALUES ('demo-student-supervisor-assignment', 'demo-student-user', 'demo-supervisor-user', 'demo-admin-user', true, '2026-08-14 20:05:54.103557+08', '2026-08-14 20:05:54.103557+08');


--
-- TOC entry 4303 (class 0 OID 17615)
-- Dependencies: 218
-- Data for Name: submissions; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- TOC entry 4304 (class 0 OID 17639)
-- Dependencies: 219
-- Data for Name: thesis_versions; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- TOC entry 4302 (class 0 OID 17601)
-- Dependencies: 217
-- Data for Name: users; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.users VALUES ('demo-student-user', 'Demo Student', 'student@hitlsvf.edu.my', 'student', '2026-08-14 20:05:54.103557+08', '2026-08-14 20:05:54.103557+08', 'student', 'pbkdf2_sha256$260000$aGl0bC1zdmYtc3R1ZGVudC1kZW1vLXNhbHQ=$9XU0NzBw+6u+AXHnq0OIf+trTDPs62DE4Xl4DfyPT3E=');
INSERT INTO public.users VALUES ('demo-supervisor-user', 'Demo Supervisor', 'supervisor@hitlsvf.edu.my', 'supervisor', '2026-08-14 20:05:54.103557+08', '2026-08-14 20:05:54.103557+08', 'supervisor', 'pbkdf2_sha256$260000$aGl0bC1zdmYtc3VwZXJ2aXNvci1kZW1vLXNhbHQ=$Xf6AXpFAKRsxOMLF4MLLgWtCXsYMqhdcbYzKMUuB4w4=');
INSERT INTO public.users VALUES ('demo-admin-user', 'Demo Admin', 'admin@hitlsvf.edu.my', 'admin', '2026-08-14 20:05:54.103557+08', '2026-08-14 20:05:54.103557+08', 'admin', 'pbkdf2_sha256$260000$aGl0bC1zdmYtYWRtaW4tZGVtby1zYWx0$RlW/OCU78r7ZEsjvo7Us4lSP6/X1ng41wcc4tLw9/x4=');
INSERT INTO public.users VALUES ('demo-examiner-user', 'Demo Examiner', 'examiner@hitlsvf.edu.my', 'examiner', '2026-08-14 20:05:54.103557+08', '2026-08-14 20:05:54.103557+08', 'examiner', 'pbkdf2_sha256$260000$aGl0bC1zdmYtZXhhbWluZXItZGVtby1zYWx0$0QVbwA1OmFqneJe0C4ZSzThiFhxJZoCCPQEouOe5mXg=');
INSERT INTO public.users VALUES ('demo-coordinator-user', 'Demo Programme Coordinator', 'coordinator@hitlsvf.edu.my', 'programme_coordinator', '2026-08-14 20:05:54.103557+08', '2026-08-14 20:05:54.103557+08', 'coordinator', 'pbkdf2_sha256$260000$aGl0bC1zdmYtY29vcmRpbmF0b3ItZGVtby1zYWx0$3/dm3x9ejD75jksaePgcwrvqdzdy1vTCD+vpkicjmFY=');


--
-- TOC entry 4086 (class 2606 OID 130114)
-- Name: ai_provider_settings ai_provider_settings_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ai_provider_settings
    ADD CONSTRAINT ai_provider_settings_pkey PRIMARY KEY (id);


--
-- TOC entry 3985 (class 2606 OID 17670)
-- Name: audit_events audit_events_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.audit_events
    ADD CONSTRAINT audit_events_pkey PRIMARY KEY (id);


--
-- TOC entry 3994 (class 2606 OID 17710)
-- Name: citations citations_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.citations
    ADD CONSTRAINT citations_pkey PRIMARY KEY (id);


--
-- TOC entry 4076 (class 2606 OID 129991)
-- Name: claim_analysis_runs claim_analysis_runs_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.claim_analysis_runs
    ADD CONSTRAINT claim_analysis_runs_pkey PRIMARY KEY (id);


--
-- TOC entry 4083 (class 2606 OID 130048)
-- Name: claim_evidence_results claim_evidence_results_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.claim_evidence_results
    ADD CONSTRAINT claim_evidence_results_pkey PRIMARY KEY (id);


--
-- TOC entry 4079 (class 2606 OID 130017)
-- Name: claims claims_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.claims
    ADD CONSTRAINT claims_pkey PRIMARY KEY (id);


--
-- TOC entry 4003 (class 2606 OID 17759)
-- Name: crossref_lookup_cache crossref_lookup_cache_lookup_key_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.crossref_lookup_cache
    ADD CONSTRAINT crossref_lookup_cache_lookup_key_key UNIQUE (lookup_key);


--
-- TOC entry 4006 (class 2606 OID 17757)
-- Name: crossref_lookup_cache crossref_lookup_cache_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.crossref_lookup_cache
    ADD CONSTRAINT crossref_lookup_cache_pkey PRIMARY KEY (id);


--
-- TOC entry 3997 (class 2606 OID 17732)
-- Name: document_references document_references_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.document_references
    ADD CONSTRAINT document_references_pkey PRIMARY KEY (id);


--
-- TOC entry 4036 (class 2606 OID 17895)
-- Name: expert_decisions expert_decisions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.expert_decisions
    ADD CONSTRAINT expert_decisions_pkey PRIMARY KEY (id);


--
-- TOC entry 4070 (class 2606 OID 129962)
-- Name: learning_policy_applications learning_policy_applications_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.learning_policy_applications
    ADD CONSTRAINT learning_policy_applications_pkey PRIMARY KEY (id);


--
-- TOC entry 4072 (class 2606 OID 129964)
-- Name: learning_policy_applications learning_policy_applications_risk_assessment_id_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.learning_policy_applications
    ADD CONSTRAINT learning_policy_applications_risk_assessment_id_key UNIQUE (risk_assessment_id);


--
-- TOC entry 4066 (class 2606 OID 129948)
-- Name: navigation_items navigation_items_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.navigation_items
    ADD CONSTRAINT navigation_items_pkey PRIMARY KEY (id);


--
-- TOC entry 4068 (class 2606 OID 129950)
-- Name: navigation_items navigation_items_route_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.navigation_items
    ADD CONSTRAINT navigation_items_route_key UNIQUE (route);


--
-- TOC entry 3988 (class 2606 OID 17693)
-- Name: parsed_documents parsed_documents_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.parsed_documents
    ADD CONSTRAINT parsed_documents_pkey PRIMARY KEY (id);


--
-- TOC entry 4060 (class 2606 OID 18005)
-- Name: reference_crawler_papers reference_crawler_papers_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reference_crawler_papers
    ADD CONSTRAINT reference_crawler_papers_pkey PRIMARY KEY (id);


--
-- TOC entry 4011 (class 2606 OID 17771)
-- Name: reference_verifications reference_verifications_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reference_verifications
    ADD CONSTRAINT reference_verifications_pkey PRIMARY KEY (id);


--
-- TOC entry 4102 (class 2606 OID 130202)
-- Name: research_library_content_versions research_library_content_vers_research_library_paper_id_ver_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.research_library_content_versions
    ADD CONSTRAINT research_library_content_vers_research_library_paper_id_ver_key UNIQUE (research_library_paper_id, version_number);


--
-- TOC entry 4105 (class 2606 OID 130200)
-- Name: research_library_content_versions research_library_content_versions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.research_library_content_versions
    ADD CONSTRAINT research_library_content_versions_pkey PRIMARY KEY (id);


--
-- TOC entry 4089 (class 2606 OID 130133)
-- Name: research_library_papers research_library_papers_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.research_library_papers
    ADD CONSTRAINT research_library_papers_pkey PRIMARY KEY (id);


--
-- TOC entry 4097 (class 2606 OID 130174)
-- Name: research_library_reference_links research_library_reference_li_research_library_paper_id_ref_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.research_library_reference_links
    ADD CONSTRAINT research_library_reference_li_research_library_paper_id_ref_key UNIQUE (research_library_paper_id, reference_id);


--
-- TOC entry 4099 (class 2606 OID 130172)
-- Name: research_library_reference_links research_library_reference_links_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.research_library_reference_links
    ADD CONSTRAINT research_library_reference_links_pkey PRIMARY KEY (id);


--
-- TOC entry 4092 (class 2606 OID 130151)
-- Name: research_library_sources research_library_sources_crawler_paper_id_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.research_library_sources
    ADD CONSTRAINT research_library_sources_crawler_paper_id_key UNIQUE (crawler_paper_id);


--
-- TOC entry 4095 (class 2606 OID 130149)
-- Name: research_library_sources research_library_sources_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.research_library_sources
    ADD CONSTRAINT research_library_sources_pkey PRIMARY KEY (id);


--
-- TOC entry 4027 (class 2606 OID 17865)
-- Name: review_queue_items review_queue_items_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.review_queue_items
    ADD CONSTRAINT review_queue_items_pkey PRIMARY KEY (id);


--
-- TOC entry 4032 (class 2606 OID 17867)
-- Name: review_queue_items review_queue_items_submission_id_risk_assessment_id_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.review_queue_items
    ADD CONSTRAINT review_queue_items_submission_id_risk_assessment_id_key UNIQUE (submission_id, risk_assessment_id);


--
-- TOC entry 4022 (class 2606 OID 17835)
-- Name: risk_assessments risk_assessments_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.risk_assessments
    ADD CONSTRAINT risk_assessments_pkey PRIMARY KEY (id);


--
-- TOC entry 4017 (class 2606 OID 17810)
-- Name: rubric_scores rubric_scores_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.rubric_scores
    ADD CONSTRAINT rubric_scores_pkey PRIMARY KEY (id);


--
-- TOC entry 3957 (class 2606 OID 17600)
-- Name: schema_migrations schema_migrations_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.schema_migrations
    ADD CONSTRAINT schema_migrations_pkey PRIMARY KEY (version);


--
-- TOC entry 4045 (class 2606 OID 17931)
-- Name: student_feedback student_feedback_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.student_feedback
    ADD CONSTRAINT student_feedback_pkey PRIMARY KEY (id);


--
-- TOC entry 4051 (class 2606 OID 17968)
-- Name: student_supervisor_assignments student_supervisor_assignments_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.student_supervisor_assignments
    ADD CONSTRAINT student_supervisor_assignments_pkey PRIMARY KEY (id);


--
-- TOC entry 4053 (class 2606 OID 17970)
-- Name: student_supervisor_assignments student_supervisor_assignments_student_id_supervisor_id_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.student_supervisor_assignments
    ADD CONSTRAINT student_supervisor_assignments_student_id_supervisor_id_key UNIQUE (student_id, supervisor_id);


--
-- TOC entry 3968 (class 2606 OID 17624)
-- Name: submissions submissions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.submissions
    ADD CONSTRAINT submissions_pkey PRIMARY KEY (id);


--
-- TOC entry 3975 (class 2606 OID 17647)
-- Name: thesis_versions thesis_versions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.thesis_versions
    ADD CONSTRAINT thesis_versions_pkey PRIMARY KEY (id);


--
-- TOC entry 3978 (class 2606 OID 17649)
-- Name: thesis_versions thesis_versions_submission_id_version_number_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.thesis_versions
    ADD CONSTRAINT thesis_versions_submission_id_version_number_key UNIQUE (submission_id, version_number);


--
-- TOC entry 3960 (class 2606 OID 17612)
-- Name: users users_email_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_email_key UNIQUE (email);


--
-- TOC entry 3962 (class 2606 OID 17610)
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);


--
-- TOC entry 3980 (class 1259 OID 17679)
-- Name: audit_events_action_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX audit_events_action_idx ON public.audit_events USING btree (action);


--
-- TOC entry 3981 (class 1259 OID 17677)
-- Name: audit_events_actor_user_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX audit_events_actor_user_id_idx ON public.audit_events USING btree (actor_user_id);


--
-- TOC entry 3982 (class 1259 OID 17678)
-- Name: audit_events_created_at_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX audit_events_created_at_idx ON public.audit_events USING btree (created_at);


--
-- TOC entry 3983 (class 1259 OID 17676)
-- Name: audit_events_entity_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX audit_events_entity_idx ON public.audit_events USING btree (entity_type, entity_id);


--
-- TOC entry 3991 (class 1259 OID 17723)
-- Name: citations_normalized_text_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX citations_normalized_text_idx ON public.citations USING btree (normalized_text);


--
-- TOC entry 3992 (class 1259 OID 17721)
-- Name: citations_parsed_document_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX citations_parsed_document_id_idx ON public.citations USING btree (parsed_document_id);


--
-- TOC entry 3995 (class 1259 OID 17722)
-- Name: citations_thesis_version_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX citations_thesis_version_id_idx ON public.citations USING btree (thesis_version_id);


--
-- TOC entry 4074 (class 1259 OID 130002)
-- Name: claim_analysis_runs_parsed_created_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX claim_analysis_runs_parsed_created_idx ON public.claim_analysis_runs USING btree (parsed_document_id, created_at DESC);


--
-- TOC entry 4081 (class 1259 OID 130064)
-- Name: claim_evidence_results_claim_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX claim_evidence_results_claim_idx ON public.claim_evidence_results USING btree (claim_id);


--
-- TOC entry 4084 (class 1259 OID 130065)
-- Name: claim_evidence_results_reference_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX claim_evidence_results_reference_idx ON public.claim_evidence_results USING btree (reference_id);


--
-- TOC entry 4077 (class 1259 OID 130034)
-- Name: claims_parsed_document_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX claims_parsed_document_idx ON public.claims USING btree (parsed_document_id);


--
-- TOC entry 4080 (class 1259 OID 130033)
-- Name: claims_run_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX claims_run_idx ON public.claims USING btree (claim_analysis_run_id, paragraph_index, sentence_index);


--
-- TOC entry 4004 (class 1259 OID 17760)
-- Name: crossref_lookup_cache_lookup_type_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX crossref_lookup_cache_lookup_type_idx ON public.crossref_lookup_cache USING btree (lookup_type);


--
-- TOC entry 4033 (class 1259 OID 17920)
-- Name: expert_decisions_created_at_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX expert_decisions_created_at_idx ON public.expert_decisions USING btree (created_at);


--
-- TOC entry 4034 (class 1259 OID 17919)
-- Name: expert_decisions_decision_type_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX expert_decisions_decision_type_idx ON public.expert_decisions USING btree (decision_type);


--
-- TOC entry 4037 (class 1259 OID 17916)
-- Name: expert_decisions_review_queue_item_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX expert_decisions_review_queue_item_id_idx ON public.expert_decisions USING btree (review_queue_item_id);


--
-- TOC entry 4038 (class 1259 OID 22334)
-- Name: expert_decisions_risk_assessment_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX expert_decisions_risk_assessment_id_idx ON public.expert_decisions USING btree (risk_assessment_id);


--
-- TOC entry 4039 (class 1259 OID 17917)
-- Name: expert_decisions_submission_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX expert_decisions_submission_id_idx ON public.expert_decisions USING btree (submission_id);


--
-- TOC entry 4040 (class 1259 OID 17918)
-- Name: expert_decisions_supervisor_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX expert_decisions_supervisor_id_idx ON public.expert_decisions USING btree (supervisor_id);


--
-- TOC entry 4073 (class 1259 OID 129975)
-- Name: learning_policy_applications_supervisor_created_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX learning_policy_applications_supervisor_created_idx ON public.learning_policy_applications USING btree (supervisor_id, created_at DESC);


--
-- TOC entry 4064 (class 1259 OID 129951)
-- Name: navigation_items_active_order_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX navigation_items_active_order_idx ON public.navigation_items USING btree (is_active, sort_order, label);


--
-- TOC entry 3986 (class 1259 OID 17701)
-- Name: parsed_documents_created_at_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX parsed_documents_created_at_idx ON public.parsed_documents USING btree (created_at);


--
-- TOC entry 3989 (class 1259 OID 17700)
-- Name: parsed_documents_status_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX parsed_documents_status_idx ON public.parsed_documents USING btree (status);


--
-- TOC entry 3990 (class 1259 OID 17699)
-- Name: parsed_documents_thesis_version_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX parsed_documents_thesis_version_id_idx ON public.parsed_documents USING btree (thesis_version_id);


--
-- TOC entry 4056 (class 1259 OID 18006)
-- Name: reference_crawler_papers_doi_unique_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX reference_crawler_papers_doi_unique_idx ON public.reference_crawler_papers USING btree (lower(doi)) WHERE ((doi IS NOT NULL) AND (doi <> ''::text));


--
-- TOC entry 4057 (class 1259 OID 18012)
-- Name: reference_crawler_papers_evidence_gin_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX reference_crawler_papers_evidence_gin_idx ON public.reference_crawler_papers USING gin (evidence_json);


--
-- TOC entry 4058 (class 1259 OID 18011)
-- Name: reference_crawler_papers_oa_status_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX reference_crawler_papers_oa_status_idx ON public.reference_crawler_papers USING btree (oa_status);


--
-- TOC entry 4061 (class 1259 OID 18009)
-- Name: reference_crawler_papers_publication_year_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX reference_crawler_papers_publication_year_idx ON public.reference_crawler_papers USING btree (publication_year);


--
-- TOC entry 4062 (class 1259 OID 18008)
-- Name: reference_crawler_papers_source_db_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX reference_crawler_papers_source_db_idx ON public.reference_crawler_papers USING btree (source_db);


--
-- TOC entry 4063 (class 1259 OID 18007)
-- Name: reference_crawler_papers_title_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX reference_crawler_papers_title_idx ON public.reference_crawler_papers USING btree (lower(title));


--
-- TOC entry 4007 (class 1259 OID 17796)
-- Name: reference_verifications_created_at_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX reference_verifications_created_at_idx ON public.reference_verifications USING btree (created_at);


--
-- TOC entry 4008 (class 1259 OID 17995)
-- Name: reference_verifications_evidence_gin_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX reference_verifications_evidence_gin_idx ON public.reference_verifications USING gin (evidence_json);


--
-- TOC entry 4009 (class 1259 OID 17793)
-- Name: reference_verifications_parsed_document_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX reference_verifications_parsed_document_id_idx ON public.reference_verifications USING btree (parsed_document_id);


--
-- TOC entry 4012 (class 1259 OID 17792)
-- Name: reference_verifications_reference_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX reference_verifications_reference_id_idx ON public.reference_verifications USING btree (reference_id);


--
-- TOC entry 4013 (class 1259 OID 17795)
-- Name: reference_verifications_status_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX reference_verifications_status_idx ON public.reference_verifications USING btree (status);


--
-- TOC entry 4014 (class 1259 OID 17794)
-- Name: reference_verifications_thesis_version_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX reference_verifications_thesis_version_id_idx ON public.reference_verifications USING btree (thesis_version_id);


--
-- TOC entry 3998 (class 1259 OID 17745)
-- Name: references_doi_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX references_doi_idx ON public.document_references USING btree (doi);


--
-- TOC entry 3999 (class 1259 OID 17743)
-- Name: references_parsed_document_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX references_parsed_document_id_idx ON public.document_references USING btree (parsed_document_id);


--
-- TOC entry 4000 (class 1259 OID 17746)
-- Name: references_publication_year_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX references_publication_year_idx ON public.document_references USING btree (publication_year);


--
-- TOC entry 4001 (class 1259 OID 17744)
-- Name: references_thesis_version_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX references_thesis_version_id_idx ON public.document_references USING btree (thesis_version_id);


--
-- TOC entry 4103 (class 1259 OID 130213)
-- Name: research_library_content_versions_paper_created_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX research_library_content_versions_paper_created_idx ON public.research_library_content_versions USING btree (research_library_paper_id, created_at DESC);


--
-- TOC entry 4087 (class 1259 OID 130139)
-- Name: research_library_papers_doi_unique_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX research_library_papers_doi_unique_idx ON public.research_library_papers USING btree (normalized_doi) WHERE (normalized_doi IS NOT NULL);


--
-- TOC entry 4090 (class 1259 OID 130140)
-- Name: research_library_papers_review_status_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX research_library_papers_review_status_idx ON public.research_library_papers USING btree (review_status, created_at DESC);


--
-- TOC entry 4100 (class 1259 OID 130185)
-- Name: research_library_reference_links_reference_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX research_library_reference_links_reference_idx ON public.research_library_reference_links USING btree (reference_id);


--
-- TOC entry 4093 (class 1259 OID 130162)
-- Name: research_library_sources_paper_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX research_library_sources_paper_idx ON public.research_library_sources USING btree (research_library_paper_id);


--
-- TOC entry 4028 (class 1259 OID 17885)
-- Name: review_queue_items_priority_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX review_queue_items_priority_idx ON public.review_queue_items USING btree (priority);


--
-- TOC entry 4029 (class 1259 OID 17884)
-- Name: review_queue_items_status_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX review_queue_items_status_idx ON public.review_queue_items USING btree (status);


--
-- TOC entry 4030 (class 1259 OID 17883)
-- Name: review_queue_items_submission_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX review_queue_items_submission_id_idx ON public.review_queue_items USING btree (submission_id);


--
-- TOC entry 4020 (class 1259 OID 17852)
-- Name: risk_assessments_parsed_document_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX risk_assessments_parsed_document_id_idx ON public.risk_assessments USING btree (parsed_document_id);


--
-- TOC entry 4023 (class 1259 OID 17853)
-- Name: risk_assessments_risk_level_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX risk_assessments_risk_level_idx ON public.risk_assessments USING btree (risk_level);


--
-- TOC entry 4024 (class 1259 OID 17854)
-- Name: risk_assessments_routing_decision_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX risk_assessments_routing_decision_idx ON public.risk_assessments USING btree (routing_decision);


--
-- TOC entry 4025 (class 1259 OID 17851)
-- Name: risk_assessments_rubric_score_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX risk_assessments_rubric_score_id_idx ON public.risk_assessments USING btree (rubric_score_id);


--
-- TOC entry 4015 (class 1259 OID 17821)
-- Name: rubric_scores_parsed_document_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX rubric_scores_parsed_document_id_idx ON public.rubric_scores USING btree (parsed_document_id);


--
-- TOC entry 4018 (class 1259 OID 17822)
-- Name: rubric_scores_thesis_version_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX rubric_scores_thesis_version_id_idx ON public.rubric_scores USING btree (thesis_version_id);


--
-- TOC entry 4019 (class 1259 OID 17823)
-- Name: rubric_scores_total_score_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX rubric_scores_total_score_idx ON public.rubric_scores USING btree (total_score);


--
-- TOC entry 4041 (class 1259 OID 17956)
-- Name: student_feedback_created_at_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX student_feedback_created_at_idx ON public.student_feedback USING btree (created_at);


--
-- TOC entry 4042 (class 1259 OID 17955)
-- Name: student_feedback_decision_status_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX student_feedback_decision_status_idx ON public.student_feedback USING btree (decision_status);


--
-- TOC entry 4043 (class 1259 OID 17954)
-- Name: student_feedback_expert_decision_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX student_feedback_expert_decision_id_idx ON public.student_feedback USING btree (expert_decision_id);


--
-- TOC entry 4046 (class 1259 OID 22335)
-- Name: student_feedback_risk_assessment_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX student_feedback_risk_assessment_id_idx ON public.student_feedback USING btree (risk_assessment_id);


--
-- TOC entry 4047 (class 1259 OID 17952)
-- Name: student_feedback_student_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX student_feedback_student_id_idx ON public.student_feedback USING btree (student_id);


--
-- TOC entry 4048 (class 1259 OID 17953)
-- Name: student_feedback_submission_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX student_feedback_submission_id_idx ON public.student_feedback USING btree (submission_id);


--
-- TOC entry 4049 (class 1259 OID 17988)
-- Name: student_supervisor_assignments_active_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX student_supervisor_assignments_active_idx ON public.student_supervisor_assignments USING btree (is_active);


--
-- TOC entry 4054 (class 1259 OID 17986)
-- Name: student_supervisor_assignments_student_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX student_supervisor_assignments_student_idx ON public.student_supervisor_assignments USING btree (student_id);


--
-- TOC entry 4055 (class 1259 OID 17987)
-- Name: student_supervisor_assignments_supervisor_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX student_supervisor_assignments_supervisor_idx ON public.student_supervisor_assignments USING btree (supervisor_id);


--
-- TOC entry 3965 (class 1259 OID 17638)
-- Name: submissions_created_at_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX submissions_created_at_idx ON public.submissions USING btree (created_at);


--
-- TOC entry 3966 (class 1259 OID 22333)
-- Name: submissions_current_version_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX submissions_current_version_id_idx ON public.submissions USING btree (current_version_id);


--
-- TOC entry 3969 (class 1259 OID 17637)
-- Name: submissions_status_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX submissions_status_idx ON public.submissions USING btree (status);


--
-- TOC entry 3970 (class 1259 OID 17635)
-- Name: submissions_student_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX submissions_student_id_idx ON public.submissions USING btree (student_id);


--
-- TOC entry 3971 (class 1259 OID 17636)
-- Name: submissions_supervisor_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX submissions_supervisor_id_idx ON public.submissions USING btree (supervisor_id);


--
-- TOC entry 3972 (class 1259 OID 17993)
-- Name: thesis_versions_markdown_engine_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX thesis_versions_markdown_engine_idx ON public.thesis_versions USING btree (markdown_engine);


--
-- TOC entry 3973 (class 1259 OID 17991)
-- Name: thesis_versions_markdown_status_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX thesis_versions_markdown_status_idx ON public.thesis_versions USING btree (markdown_status);


--
-- TOC entry 3976 (class 1259 OID 17660)
-- Name: thesis_versions_submission_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX thesis_versions_submission_id_idx ON public.thesis_versions USING btree (submission_id);


--
-- TOC entry 3979 (class 1259 OID 17661)
-- Name: thesis_versions_uploaded_at_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX thesis_versions_uploaded_at_idx ON public.thesis_versions USING btree (uploaded_at);


--
-- TOC entry 3958 (class 1259 OID 17613)
-- Name: users_email_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX users_email_idx ON public.users USING btree (email);


--
-- TOC entry 3963 (class 1259 OID 17614)
-- Name: users_role_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX users_role_idx ON public.users USING btree (role);


--
-- TOC entry 3964 (class 1259 OID 17958)
-- Name: users_username_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX users_username_idx ON public.users USING btree (username);


--
-- TOC entry 4150 (class 2606 OID 130115)
-- Name: ai_provider_settings ai_provider_settings_updated_by_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ai_provider_settings
    ADD CONSTRAINT ai_provider_settings_updated_by_user_id_fkey FOREIGN KEY (updated_by_user_id) REFERENCES public.users(id);


--
-- TOC entry 4111 (class 2606 OID 17671)
-- Name: audit_events audit_events_actor_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.audit_events
    ADD CONSTRAINT audit_events_actor_user_id_fkey FOREIGN KEY (actor_user_id) REFERENCES public.users(id);


--
-- TOC entry 4113 (class 2606 OID 17711)
-- Name: citations citations_parsed_document_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.citations
    ADD CONSTRAINT citations_parsed_document_id_fkey FOREIGN KEY (parsed_document_id) REFERENCES public.parsed_documents(id);


--
-- TOC entry 4114 (class 2606 OID 17716)
-- Name: citations citations_thesis_version_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.citations
    ADD CONSTRAINT citations_thesis_version_id_fkey FOREIGN KEY (thesis_version_id) REFERENCES public.thesis_versions(id);


--
-- TOC entry 4142 (class 2606 OID 129992)
-- Name: claim_analysis_runs claim_analysis_runs_parsed_document_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.claim_analysis_runs
    ADD CONSTRAINT claim_analysis_runs_parsed_document_id_fkey FOREIGN KEY (parsed_document_id) REFERENCES public.parsed_documents(id);


--
-- TOC entry 4143 (class 2606 OID 129997)
-- Name: claim_analysis_runs claim_analysis_runs_thesis_version_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.claim_analysis_runs
    ADD CONSTRAINT claim_analysis_runs_thesis_version_id_fkey FOREIGN KEY (thesis_version_id) REFERENCES public.thesis_versions(id);


--
-- TOC entry 4147 (class 2606 OID 130054)
-- Name: claim_evidence_results claim_evidence_results_citation_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.claim_evidence_results
    ADD CONSTRAINT claim_evidence_results_citation_id_fkey FOREIGN KEY (citation_id) REFERENCES public.citations(id);


--
-- TOC entry 4148 (class 2606 OID 130049)
-- Name: claim_evidence_results claim_evidence_results_claim_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.claim_evidence_results
    ADD CONSTRAINT claim_evidence_results_claim_id_fkey FOREIGN KEY (claim_id) REFERENCES public.claims(id);


--
-- TOC entry 4149 (class 2606 OID 130059)
-- Name: claim_evidence_results claim_evidence_results_reference_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.claim_evidence_results
    ADD CONSTRAINT claim_evidence_results_reference_id_fkey FOREIGN KEY (reference_id) REFERENCES public.document_references(id);


--
-- TOC entry 4144 (class 2606 OID 130018)
-- Name: claims claims_claim_analysis_run_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.claims
    ADD CONSTRAINT claims_claim_analysis_run_id_fkey FOREIGN KEY (claim_analysis_run_id) REFERENCES public.claim_analysis_runs(id);


--
-- TOC entry 4145 (class 2606 OID 130023)
-- Name: claims claims_parsed_document_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.claims
    ADD CONSTRAINT claims_parsed_document_id_fkey FOREIGN KEY (parsed_document_id) REFERENCES public.parsed_documents(id);


--
-- TOC entry 4146 (class 2606 OID 130028)
-- Name: claims claims_thesis_version_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.claims
    ADD CONSTRAINT claims_thesis_version_id_fkey FOREIGN KEY (thesis_version_id) REFERENCES public.thesis_versions(id);


--
-- TOC entry 4115 (class 2606 OID 17733)
-- Name: document_references document_references_parsed_document_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.document_references
    ADD CONSTRAINT document_references_parsed_document_id_fkey FOREIGN KEY (parsed_document_id) REFERENCES public.parsed_documents(id);


--
-- TOC entry 4116 (class 2606 OID 17738)
-- Name: document_references document_references_thesis_version_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.document_references
    ADD CONSTRAINT document_references_thesis_version_id_fkey FOREIGN KEY (thesis_version_id) REFERENCES public.thesis_versions(id);


--
-- TOC entry 4129 (class 2606 OID 17896)
-- Name: expert_decisions expert_decisions_review_queue_item_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.expert_decisions
    ADD CONSTRAINT expert_decisions_review_queue_item_id_fkey FOREIGN KEY (review_queue_item_id) REFERENCES public.review_queue_items(id);


--
-- TOC entry 4130 (class 2606 OID 17906)
-- Name: expert_decisions expert_decisions_risk_assessment_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.expert_decisions
    ADD CONSTRAINT expert_decisions_risk_assessment_id_fkey FOREIGN KEY (risk_assessment_id) REFERENCES public.risk_assessments(id);


--
-- TOC entry 4131 (class 2606 OID 17901)
-- Name: expert_decisions expert_decisions_submission_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.expert_decisions
    ADD CONSTRAINT expert_decisions_submission_id_fkey FOREIGN KEY (submission_id) REFERENCES public.submissions(id);


--
-- TOC entry 4132 (class 2606 OID 17911)
-- Name: expert_decisions expert_decisions_supervisor_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.expert_decisions
    ADD CONSTRAINT expert_decisions_supervisor_id_fkey FOREIGN KEY (supervisor_id) REFERENCES public.users(id);


--
-- TOC entry 4140 (class 2606 OID 129965)
-- Name: learning_policy_applications learning_policy_applications_risk_assessment_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.learning_policy_applications
    ADD CONSTRAINT learning_policy_applications_risk_assessment_id_fkey FOREIGN KEY (risk_assessment_id) REFERENCES public.risk_assessments(id);


--
-- TOC entry 4141 (class 2606 OID 129970)
-- Name: learning_policy_applications learning_policy_applications_supervisor_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.learning_policy_applications
    ADD CONSTRAINT learning_policy_applications_supervisor_id_fkey FOREIGN KEY (supervisor_id) REFERENCES public.users(id);


--
-- TOC entry 4112 (class 2606 OID 17694)
-- Name: parsed_documents parsed_documents_thesis_version_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.parsed_documents
    ADD CONSTRAINT parsed_documents_thesis_version_id_fkey FOREIGN KEY (thesis_version_id) REFERENCES public.thesis_versions(id);


--
-- TOC entry 4117 (class 2606 OID 17787)
-- Name: reference_verifications reference_verifications_lookup_cache_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reference_verifications
    ADD CONSTRAINT reference_verifications_lookup_cache_id_fkey FOREIGN KEY (lookup_cache_id) REFERENCES public.crossref_lookup_cache(id);


--
-- TOC entry 4118 (class 2606 OID 17777)
-- Name: reference_verifications reference_verifications_parsed_document_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reference_verifications
    ADD CONSTRAINT reference_verifications_parsed_document_id_fkey FOREIGN KEY (parsed_document_id) REFERENCES public.parsed_documents(id);


--
-- TOC entry 4119 (class 2606 OID 17772)
-- Name: reference_verifications reference_verifications_reference_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reference_verifications
    ADD CONSTRAINT reference_verifications_reference_id_fkey FOREIGN KEY (reference_id) REFERENCES public.document_references(id);


--
-- TOC entry 4120 (class 2606 OID 17782)
-- Name: reference_verifications reference_verifications_thesis_version_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reference_verifications
    ADD CONSTRAINT reference_verifications_thesis_version_id_fkey FOREIGN KEY (thesis_version_id) REFERENCES public.thesis_versions(id);


--
-- TOC entry 4156 (class 2606 OID 130203)
-- Name: research_library_content_versions research_library_content_version_research_library_paper_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.research_library_content_versions
    ADD CONSTRAINT research_library_content_version_research_library_paper_id_fkey FOREIGN KEY (research_library_paper_id) REFERENCES public.research_library_papers(id) ON DELETE RESTRICT;


--
-- TOC entry 4157 (class 2606 OID 130208)
-- Name: research_library_content_versions research_library_content_versions_created_by_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.research_library_content_versions
    ADD CONSTRAINT research_library_content_versions_created_by_user_id_fkey FOREIGN KEY (created_by_user_id) REFERENCES public.users(id);


--
-- TOC entry 4151 (class 2606 OID 130134)
-- Name: research_library_papers research_library_papers_ingested_by_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.research_library_papers
    ADD CONSTRAINT research_library_papers_ingested_by_user_id_fkey FOREIGN KEY (ingested_by_user_id) REFERENCES public.users(id);


--
-- TOC entry 4154 (class 2606 OID 130180)
-- Name: research_library_reference_links research_library_reference_links_reference_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.research_library_reference_links
    ADD CONSTRAINT research_library_reference_links_reference_id_fkey FOREIGN KEY (reference_id) REFERENCES public.document_references(id);


--
-- TOC entry 4155 (class 2606 OID 130175)
-- Name: research_library_reference_links research_library_reference_links_research_library_paper_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.research_library_reference_links
    ADD CONSTRAINT research_library_reference_links_research_library_paper_id_fkey FOREIGN KEY (research_library_paper_id) REFERENCES public.research_library_papers(id);


--
-- TOC entry 4152 (class 2606 OID 130157)
-- Name: research_library_sources research_library_sources_crawler_paper_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.research_library_sources
    ADD CONSTRAINT research_library_sources_crawler_paper_id_fkey FOREIGN KEY (crawler_paper_id) REFERENCES public.reference_crawler_papers(id) ON DELETE RESTRICT;


--
-- TOC entry 4153 (class 2606 OID 130152)
-- Name: research_library_sources research_library_sources_research_library_paper_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.research_library_sources
    ADD CONSTRAINT research_library_sources_research_library_paper_id_fkey FOREIGN KEY (research_library_paper_id) REFERENCES public.research_library_papers(id) ON DELETE RESTRICT;


--
-- TOC entry 4126 (class 2606 OID 17873)
-- Name: review_queue_items review_queue_items_parsed_document_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.review_queue_items
    ADD CONSTRAINT review_queue_items_parsed_document_id_fkey FOREIGN KEY (parsed_document_id) REFERENCES public.parsed_documents(id);


--
-- TOC entry 4127 (class 2606 OID 17878)
-- Name: review_queue_items review_queue_items_risk_assessment_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.review_queue_items
    ADD CONSTRAINT review_queue_items_risk_assessment_id_fkey FOREIGN KEY (risk_assessment_id) REFERENCES public.risk_assessments(id);


--
-- TOC entry 4128 (class 2606 OID 17868)
-- Name: review_queue_items review_queue_items_submission_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.review_queue_items
    ADD CONSTRAINT review_queue_items_submission_id_fkey FOREIGN KEY (submission_id) REFERENCES public.submissions(id);


--
-- TOC entry 4123 (class 2606 OID 17841)
-- Name: risk_assessments risk_assessments_parsed_document_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.risk_assessments
    ADD CONSTRAINT risk_assessments_parsed_document_id_fkey FOREIGN KEY (parsed_document_id) REFERENCES public.parsed_documents(id);


--
-- TOC entry 4124 (class 2606 OID 17836)
-- Name: risk_assessments risk_assessments_rubric_score_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.risk_assessments
    ADD CONSTRAINT risk_assessments_rubric_score_id_fkey FOREIGN KEY (rubric_score_id) REFERENCES public.rubric_scores(id);


--
-- TOC entry 4125 (class 2606 OID 17846)
-- Name: risk_assessments risk_assessments_thesis_version_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.risk_assessments
    ADD CONSTRAINT risk_assessments_thesis_version_id_fkey FOREIGN KEY (thesis_version_id) REFERENCES public.thesis_versions(id);


--
-- TOC entry 4121 (class 2606 OID 17811)
-- Name: rubric_scores rubric_scores_parsed_document_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.rubric_scores
    ADD CONSTRAINT rubric_scores_parsed_document_id_fkey FOREIGN KEY (parsed_document_id) REFERENCES public.parsed_documents(id);


--
-- TOC entry 4122 (class 2606 OID 17816)
-- Name: rubric_scores rubric_scores_thesis_version_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.rubric_scores
    ADD CONSTRAINT rubric_scores_thesis_version_id_fkey FOREIGN KEY (thesis_version_id) REFERENCES public.thesis_versions(id);


--
-- TOC entry 4133 (class 2606 OID 17942)
-- Name: student_feedback student_feedback_expert_decision_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.student_feedback
    ADD CONSTRAINT student_feedback_expert_decision_id_fkey FOREIGN KEY (expert_decision_id) REFERENCES public.expert_decisions(id);


--
-- TOC entry 4134 (class 2606 OID 17947)
-- Name: student_feedback student_feedback_risk_assessment_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.student_feedback
    ADD CONSTRAINT student_feedback_risk_assessment_id_fkey FOREIGN KEY (risk_assessment_id) REFERENCES public.risk_assessments(id);


--
-- TOC entry 4135 (class 2606 OID 17932)
-- Name: student_feedback student_feedback_student_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.student_feedback
    ADD CONSTRAINT student_feedback_student_id_fkey FOREIGN KEY (student_id) REFERENCES public.users(id);


--
-- TOC entry 4136 (class 2606 OID 17937)
-- Name: student_feedback student_feedback_submission_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.student_feedback
    ADD CONSTRAINT student_feedback_submission_id_fkey FOREIGN KEY (submission_id) REFERENCES public.submissions(id);


--
-- TOC entry 4137 (class 2606 OID 17981)
-- Name: student_supervisor_assignments student_supervisor_assignments_assigned_by_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.student_supervisor_assignments
    ADD CONSTRAINT student_supervisor_assignments_assigned_by_user_id_fkey FOREIGN KEY (assigned_by_user_id) REFERENCES public.users(id);


--
-- TOC entry 4138 (class 2606 OID 17971)
-- Name: student_supervisor_assignments student_supervisor_assignments_student_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.student_supervisor_assignments
    ADD CONSTRAINT student_supervisor_assignments_student_id_fkey FOREIGN KEY (student_id) REFERENCES public.users(id);


--
-- TOC entry 4139 (class 2606 OID 17976)
-- Name: student_supervisor_assignments student_supervisor_assignments_supervisor_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.student_supervisor_assignments
    ADD CONSTRAINT student_supervisor_assignments_supervisor_id_fkey FOREIGN KEY (supervisor_id) REFERENCES public.users(id);


--
-- TOC entry 4106 (class 2606 OID 22328)
-- Name: submissions submissions_current_version_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.submissions
    ADD CONSTRAINT submissions_current_version_id_fkey FOREIGN KEY (current_version_id) REFERENCES public.thesis_versions(id);


--
-- TOC entry 4107 (class 2606 OID 17625)
-- Name: submissions submissions_student_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.submissions
    ADD CONSTRAINT submissions_student_id_fkey FOREIGN KEY (student_id) REFERENCES public.users(id);


--
-- TOC entry 4108 (class 2606 OID 17630)
-- Name: submissions submissions_supervisor_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.submissions
    ADD CONSTRAINT submissions_supervisor_id_fkey FOREIGN KEY (supervisor_id) REFERENCES public.users(id);


--
-- TOC entry 4109 (class 2606 OID 17655)
-- Name: thesis_versions thesis_versions_created_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.thesis_versions
    ADD CONSTRAINT thesis_versions_created_by_fkey FOREIGN KEY (created_by) REFERENCES public.users(id);


--
-- TOC entry 4110 (class 2606 OID 17650)
-- Name: thesis_versions thesis_versions_submission_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.thesis_versions
    ADD CONSTRAINT thesis_versions_submission_id_fkey FOREIGN KEY (submission_id) REFERENCES public.submissions(id);


-- Completed on 2026-08-16 14:22:56 +08

--
-- PostgreSQL database dump complete
--

\unrestrict RelIM4ncnAAdn7dMhMX08d4tst9o2pqqc0EDX3VJyH94uQHruhI0FBGh7dzrhPV

