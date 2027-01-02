-- ==============================================================================
-- MomNMe! — Complete Supabase PostgreSQL Schema
-- Every Stage. Every Moment. Every Mother.
-- ==============================================================================
-- Compatible with Supabase PostgreSQL 15+ (and vanilla PostgreSQL 16).
-- Run this migration first, followed by 002_rls_and_storage.sql and 003_seed_reference.sql.

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Helper trigger for updated_at
CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS TRIGGER LANGUAGE plpgsql SET search_path = public AS $$
BEGIN
  NEW.updated_at = NOW();
  RETURN NEW;
END;
$$;

-- ==============================================================================
-- 1. USER, AUTHENTICATION & ACCESS
-- ==============================================================================
CREATE TABLE IF NOT EXISTS public.profiles (
  id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  email TEXT,
  phone TEXT,
  full_name TEXT NOT NULL DEFAULT '',
  date_of_birth DATE,
  city TEXT,
  state TEXT DEFAULT 'Tamil Nadu',
  preferred_language TEXT NOT NULL DEFAULT 'en' CHECK (preferred_language IN ('en', 'ta')),
  role TEXT NOT NULL DEFAULT 'mother' CHECK (role IN ('mother', 'partner', 'admin', 'clinician')),
  blood_group TEXT CHECK (blood_group IN ('A+','A-','B+','B-','AB+','AB-','O+','O-','Unknown')),
  height_cm NUMERIC(5,2),
  weight_kg NUMERIC(5,2),
  previous_conditions JSONB NOT NULL DEFAULT '[]'::jsonb,
  current_medicines JSONB NOT NULL DEFAULT '[]'::jsonb,
  onboarding_completed BOOLEAN NOT NULL DEFAULT FALSE,
  onboarding_step INTEGER NOT NULL DEFAULT 1,
  consent_accepted_at TIMESTAMPTZ,
  consent_version TEXT DEFAULT '1.0',
  deleted_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.user_preferences (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL UNIQUE REFERENCES public.profiles(id) ON DELETE CASCADE,
  language TEXT NOT NULL DEFAULT 'en' CHECK (language IN ('en', 'ta')),
  timezone TEXT NOT NULL DEFAULT 'Asia/Kolkata',
  dietary_preference TEXT NOT NULL DEFAULT 'vegetarian' CHECK (dietary_preference IN ('vegetarian', 'non_vegetarian', 'vegan', 'eggetarian', 'other')),
  food_allergies JSONB NOT NULL DEFAULT '[]'::jsonb,
  disliked_foods JSONB NOT NULL DEFAULT '[]'::jsonb,
  preferred_foods JSONB NOT NULL DEFAULT '[]'::jsonb,
  local_foods JSONB NOT NULL DEFAULT '[]'::jsonb,
  medical_dietary_restrictions TEXT,
  doctor_prescribed_diet TEXT,
  voice_enabled BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.user_settings (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL UNIQUE REFERENCES public.profiles(id) ON DELETE CASCADE,
  show_sensitive_on_lockscreen BOOLEAN NOT NULL DEFAULT FALSE,
  ai_save_conversations BOOLEAN NOT NULL DEFAULT TRUE,
  analytics_opt_in BOOLEAN NOT NULL DEFAULT FALSE,
  theme TEXT NOT NULL DEFAULT 'light',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.emergency_contacts (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  relationship TEXT,
  phone TEXT NOT NULL,
  is_primary BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ==============================================================================
-- 2. MATERNAL JOURNEY
-- ==============================================================================
CREATE TABLE IF NOT EXISTS public.maternal_stages (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  stage TEXT NOT NULL CHECK (stage IN ('pre_pregnancy', 'pregnancy', 'postpartum')),
  is_current BOOLEAN NOT NULL DEFAULT TRUE,
  started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  ended_at TIMESTAMPTZ,
  transition_notes TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_maternal_stages_user ON public.maternal_stages(user_id, is_current);

CREATE TABLE IF NOT EXISTS public.pregnancy_profiles (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  stage_id UUID REFERENCES public.maternal_stages(id) ON DELETE SET NULL,
  lmp_date DATE,
  expected_delivery_date DATE,
  current_week INTEGER CHECK (current_week IS NULL OR (current_week >= 1 AND current_week <= 44)),
  fetus_count TEXT NOT NULL DEFAULT 'one' CHECK (fetus_count IN ('one', 'multiple', 'unsure')),
  high_risk_flags JSONB NOT NULL DEFAULT '[]'::jsonb,
  notes TEXT,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.postpartum_profiles (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  stage_id UUID REFERENCES public.maternal_stages(id) ON DELETE SET NULL,
  delivery_date DATE,
  delivery_type TEXT CHECK (delivery_type IN ('vaginal', 'c_section', 'other')),
  baby_count INTEGER NOT NULL DEFAULT 1,
  is_breastfeeding BOOLEAN NOT NULL DEFAULT TRUE,
  complications TEXT,
  recovery_concerns TEXT,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.menstrual_cycles (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  period_start_date DATE NOT NULL,
  period_end_date DATE,
  cycle_length_days INTEGER,
  flow_intensity TEXT CHECK (flow_intensity IN ('light', 'medium', 'heavy')),
  cycle_regularity TEXT CHECK (cycle_regularity IN ('regular', 'somewhat_irregular', 'irregular', 'unsure')),
  notes TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_menstrual_cycles_user_date ON public.menstrual_cycles(user_id, period_start_date DESC);

CREATE TABLE IF NOT EXISTS public.menstrual_symptoms (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  cycle_id UUID REFERENCES public.menstrual_cycles(id) ON DELETE CASCADE,
  recorded_date DATE NOT NULL,
  symptom_name TEXT NOT NULL,
  intensity INTEGER CHECK (intensity BETWEEN 1 AND 5),
  notes TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.health_measurements (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  stage TEXT NOT NULL,
  measurement_type TEXT NOT NULL CHECK (measurement_type IN ('weight_kg','blood_pressure','blood_glucose','hemoglobin','heart_rate','temperature_c','fetal_movement','sleep_hours','wellness')),
  value_primary NUMERIC(8,2),
  value_secondary NUMERIC(8,2),
  unit TEXT,
  source TEXT NOT NULL DEFAULT 'user_entered' CHECK (source IN ('user_entered','clinician_confirmed','device')),
  recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_health_measurements_user_date ON public.health_measurements(user_id, recorded_at DESC);

CREATE TABLE IF NOT EXISTS public.health_goals (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  stage TEXT NOT NULL,
  title TEXT NOT NULL,
  category TEXT NOT NULL CHECK (category IN ('nutrition','sleep','activity','checkups','mental_wellbeing','other')),
  target_value NUMERIC(8,2),
  current_value NUMERIC(8,2) NOT NULL DEFAULT 0,
  unit TEXT,
  status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','completed','paused')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ==============================================================================
-- 3. NUTRITION (Indian Food Composition & 3-Choice Replacement)
-- ==============================================================================
CREATE TABLE IF NOT EXISTS public.food_catalog (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  code TEXT NOT NULL UNIQUE,
  name_en TEXT NOT NULL,
  name_ta TEXT NOT NULL,
  category TEXT NOT NULL,
  dietary_type TEXT NOT NULL CHECK (dietary_type IN ('vegetarian','non_vegetarian','vegan','eggetarian')),
  serving_size_label TEXT NOT NULL,
  serving_grams NUMERIC(7,2) NOT NULL,
  region_tags JSONB NOT NULL DEFAULT '[]'::jsonb,
  season_tags JSONB NOT NULL DEFAULT '["all"]'::jsonb,
  stage_suitability JSONB NOT NULL DEFAULT '["pre_pregnancy","pregnancy","postpartum"]'::jsonb,
  allergen_tags JSONB NOT NULL DEFAULT '[]'::jsonb,
  caution_note_en TEXT,
  caution_note_ta TEXT,
  source_reference TEXT NOT NULL DEFAULT 'IFCT-2017 / NIN Reference Estimate (Clinician review pending)',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.food_nutrients (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  food_id UUID NOT NULL REFERENCES public.food_catalog(id) ON DELETE CASCADE,
  nutrient_key TEXT NOT NULL CHECK (nutrient_key IN ('iron','calcium','protein','folate','vitamin_d','vitamin_b12','vitamin_c','omega_3','fibre')),
  amount_per_serving NUMERIC(8,3) NOT NULL,
  unit TEXT NOT NULL,
  UNIQUE (food_id, nutrient_key)
);

CREATE TABLE IF NOT EXISTS public.nutrition_goals (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  stage TEXT NOT NULL,
  nutrient_key TEXT NOT NULL,
  target_amount NUMERIC(8,3) NOT NULL,
  unit TEXT NOT NULL,
  source_reference TEXT NOT NULL DEFAULT 'ICMR-NIN 2020 Reference (Clinician review configurable)',
  is_custom BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (user_id, stage, nutrient_key)
);

CREATE TABLE IF NOT EXISTS public.meal_plans (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  stage TEXT NOT NULL,
  week_start_date DATE NOT NULL,
  region TEXT DEFAULT 'Tamil Nadu',
  season TEXT DEFAULT 'all',
  status TEXT NOT NULL DEFAULT 'active',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.meal_plan_items (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  meal_plan_id UUID NOT NULL REFERENCES public.meal_plans(id) ON DELETE CASCADE,
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  food_id UUID REFERENCES public.food_catalog(id) ON DELETE SET NULL,
  food_name_en TEXT NOT NULL,
  food_name_ta TEXT NOT NULL,
  day_of_week INTEGER NOT NULL CHECK (day_of_week BETWEEN 0 AND 6),
  planned_date DATE NOT NULL,
  meal_type TEXT NOT NULL CHECK (meal_type IN ('breakfast','mid_morning','lunch','evening_snack','dinner')),
  suggested_time TEXT NOT NULL,
  portion_label TEXT NOT NULL,
  primary_nutrient TEXT,
  nutrients_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_meal_plan_items_user_date ON public.meal_plan_items(user_id, planned_date);

CREATE TABLE IF NOT EXISTS public.food_logs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  meal_plan_item_id UUID REFERENCES public.meal_plan_items(id) ON DELETE SET NULL,
  food_id UUID REFERENCES public.food_catalog(id) ON DELETE SET NULL,
  log_date DATE NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('planned','completed','missed','snoozed','replaced')),
  food_name TEXT NOT NULL,
  portion_label TEXT,
  nutrients_consumed JSONB NOT NULL DEFAULT '{}'::jsonb,
  logged_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  source TEXT NOT NULL DEFAULT 'app',
  idempotency_key TEXT UNIQUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_food_logs_user_date ON public.food_logs(user_id, log_date DESC);

CREATE TABLE IF NOT EXISTS public.food_replacements (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  missed_food_log_id UUID REFERENCES public.food_logs(id) ON DELETE SET NULL,
  original_food_id UUID REFERENCES public.food_catalog(id) ON DELETE SET NULL,
  selected_food_id UUID REFERENCES public.food_catalog(id) ON DELETE SET NULL,
  target_nutrient TEXT NOT NULL,
  choices_json JSONB NOT NULL DEFAULT '[]'::jsonb,
  selected_choice_index INTEGER,
  applied_to_next_week BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.nutrition_weekly_reports (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  stage TEXT NOT NULL,
  week_start_date DATE NOT NULL,
  total_planned INTEGER NOT NULL DEFAULT 0,
  total_completed INTEGER NOT NULL DEFAULT 0,
  total_missed INTEGER NOT NULL DEFAULT 0,
  completion_percent NUMERIC(5,2) NOT NULL DEFAULT 0,
  nutrient_totals JSONB NOT NULL DEFAULT '{}'::jsonb,
  gaps_json JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (user_id, week_start_date)
);

-- ==============================================================================
-- 4. SYMPTOMS & DETERMINISTIC CLINICAL WARNING ENGINE
-- ==============================================================================
CREATE TABLE IF NOT EXISTS public.warning_rules (
  rule_id TEXT PRIMARY KEY,
  version TEXT NOT NULL DEFAULT '1.0',
  applicable_stage TEXT NOT NULL,
  symptom_keys JSONB NOT NULL DEFAULT '[]'::jsonb,
  trigger_conditions JSONB NOT NULL DEFAULT '{}'::jsonb,
  severity TEXT NOT NULL CHECK (severity IN ('informational','monitor','contact_professional','urgent')),
  title_en TEXT NOT NULL,
  title_ta TEXT NOT NULL,
  recommended_action_en TEXT NOT NULL,
  recommended_action_ta TEXT NOT NULL,
  clinical_source TEXT NOT NULL,
  review_date DATE NOT NULL,
  is_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS public.symptom_records (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  stage TEXT NOT NULL,
  symptom_name TEXT NOT NULL,
  severity_score INTEGER NOT NULL CHECK (severity_score BETWEEN 1 AND 5),
  duration_hours NUMERIC(6,2),
  frequency TEXT,
  input_mode TEXT NOT NULL DEFAULT 'form' CHECK (input_mode IN ('form','text','voice','ai_confirmed')),
  notes TEXT,
  recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_symptom_records_user ON public.symptom_records(user_id, recorded_at DESC);

CREATE TABLE IF NOT EXISTS public.symptom_assessments (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  symptom_record_id UUID REFERENCES public.symptom_records(id) ON DELETE CASCADE,
  matched_rule_id TEXT REFERENCES public.warning_rules(rule_id),
  rule_version TEXT,
  concern_level TEXT NOT NULL CHECK (concern_level IN ('informational','monitor','contact_professional','urgent')),
  historical_pattern TEXT,
  change_summary TEXT,
  recommended_action_en TEXT NOT NULL,
  recommended_action_ta TEXT NOT NULL,
  disclaimer TEXT NOT NULL DEFAULT 'Rule-based guidance only; not a medical diagnosis.',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.health_alerts (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  stage TEXT NOT NULL,
  severity TEXT NOT NULL CHECK (severity IN ('informational','monitor','contact_professional','urgent')),
  title TEXT NOT NULL,
  message TEXT NOT NULL,
  recommended_action TEXT NOT NULL,
  source_rule_id TEXT,
  is_dismissed BOOLEAN NOT NULL DEFAULT FALSE,
  related_record_id UUID,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ==============================================================================
-- 5. MEDICAL RECORDS, CONSULTATIONS, APPOINTMENTS & FOLLOW-UPS
-- ==============================================================================
CREATE TABLE IF NOT EXISTS public.medical_documents (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  document_type TEXT NOT NULL CHECK (document_type IN ('prescription','lab_report','scan_report','discharge_summary','vaccination_card','other')),
  title TEXT NOT NULL,
  storage_bucket TEXT NOT NULL DEFAULT 'medical-documents',
  storage_path TEXT NOT NULL,
  mime_type TEXT NOT NULL,
  file_size_bytes BIGINT NOT NULL,
  uploaded_for TEXT NOT NULL DEFAULT 'mother' CHECK (uploaded_for IN ('mother','baby')),
  baby_id UUID,
  document_date DATE,
  extraction_status TEXT NOT NULL DEFAULT 'pending' CHECK (extraction_status IN ('pending','completed','partial','failed','unreadable')),
  verification_status TEXT NOT NULL DEFAULT 'user_uploaded' CHECK (verification_status IN ('user_uploaded','pending_review','clinician_verified')),
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_medical_documents_user ON public.medical_documents(user_id, created_at DESC);

CREATE TABLE IF NOT EXISTS public.document_extractions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  document_id UUID NOT NULL REFERENCES public.medical_documents(id) ON DELETE CASCADE,
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  extracted_text TEXT,
  summary TEXT,
  key_fields JSONB NOT NULL DEFAULT '{}'::jsonb,
  confidence_note TEXT,
  engine TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.consultations (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  doctor_name TEXT NOT NULL,
  hospital TEXT,
  consultation_date DATE NOT NULL,
  consultation_time TEXT,
  purpose TEXT,
  notes TEXT,
  document_id UUID REFERENCES public.medical_documents(id) ON DELETE SET NULL,
  follow_up_date DATE,
  voice_note_transcript TEXT,
  voice_note_label TEXT NOT NULL DEFAULT 'Patient-created recollection (not verified doctor instruction)',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.prescriptions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  consultation_id UUID REFERENCES public.consultations(id) ON DELETE SET NULL,
  document_id UUID REFERENCES public.medical_documents(id) ON DELETE SET NULL,
  medicine_name TEXT NOT NULL,
  dosage TEXT,
  frequency TEXT,
  prescribed_date DATE,
  source TEXT NOT NULL DEFAULT 'user_entered',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.appointments (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  patient_type TEXT NOT NULL DEFAULT 'mother' CHECK (patient_type IN ('mother','baby')),
  baby_id UUID,
  title TEXT NOT NULL,
  appointment_type TEXT NOT NULL DEFAULT 'checkup' CHECK (appointment_type IN ('antenatal','scan','lab_test','postpartum','pediatric','vaccination','checkup','other')),
  recommended_date DATE,
  scheduled_date DATE NOT NULL,
  scheduled_time TEXT,
  doctor_name TEXT,
  hospital TEXT,
  status TEXT NOT NULL DEFAULT 'upcoming' CHECK (status IN ('upcoming','completed','missed','rescheduled')),
  attached_document_id UUID REFERENCES public.medical_documents(id) ON DELETE SET NULL,
  notes TEXT,
  next_followup_date DATE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_appointments_user_date ON public.appointments(user_id, scheduled_date);

CREATE TABLE IF NOT EXISTS public.followup_tasks (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  appointment_id UUID REFERENCES public.appointments(id) ON DELETE SET NULL,
  title TEXT NOT NULL,
  description TEXT,
  due_date DATE,
  priority TEXT NOT NULL DEFAULT 'medium' CHECK (priority IN ('low','medium','high')),
  status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open','completed','dismissed')),
  source_event TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.doctor_summaries (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  stage TEXT NOT NULL,
  date_from DATE,
  date_to DATE,
  summary_payload JSONB NOT NULL,
  share_token TEXT UNIQUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ==============================================================================
-- 6. POSTPARTUM & BABY HEALTH RECORDS (Strictly Separated)
-- ==============================================================================
CREATE TABLE IF NOT EXISTS public.mother_recovery (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  bleeding_level TEXT CHECK (bleeding_level IN ('none','light','moderate','heavy')),
  pain_level INTEGER CHECK (pain_level BETWEEN 0 AND 10),
  wound_status TEXT,
  fatigue_level INTEGER CHECK (fatigue_level BETWEEN 1 AND 5),
  fever_reported BOOLEAN NOT NULL DEFAULT FALSE,
  notes TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.mother_mood (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  mood_label TEXT NOT NULL CHECK (mood_label IN ('happy','calm','sad','anxious','irritable','overwhelmed')),
  mood_score INTEGER NOT NULL CHECK (mood_score BETWEEN 1 AND 5),
  stress_level INTEGER CHECK (stress_level BETWEEN 1 AND 5),
  energy_level INTEGER CHECK (energy_level BETWEEN 1 AND 5),
  needs_support BOOLEAN NOT NULL DEFAULT FALSE,
  epds_score INTEGER,
  distress_flag BOOLEAN NOT NULL DEFAULT FALSE,
  notes TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.mother_sleep (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  bedtime TIMESTAMPTZ,
  wake_time TIMESTAMPTZ,
  duration_hours NUMERIC(4,2) NOT NULL,
  interruptions INTEGER NOT NULL DEFAULT 0,
  wake_reason TEXT,
  quality_score INTEGER CHECK (quality_score BETWEEN 1 AND 5),
  fatigue_level INTEGER CHECK (fatigue_level BETWEEN 1 AND 5),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.breastfeeding_logs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  baby_id UUID,
  started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  duration_minutes INTEGER NOT NULL,
  side TEXT CHECK (side IN ('left','right','both','formula','combo')),
  difficulty_notes TEXT,
  discomfort_reported BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.baby_profiles (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  date_of_birth DATE NOT NULL,
  sex TEXT CHECK (sex IN ('female','male','other','prefer_not_to_say')),
  birth_weight_kg NUMERIC(5,3),
  birth_length_cm NUMERIC(5,2),
  head_circumference_cm NUMERIC(5,2),
  gestational_age_weeks NUMERIC(4,1),
  birth_notes TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.baby_growth (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  baby_id UUID NOT NULL REFERENCES public.baby_profiles(id) ON DELETE CASCADE,
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  measured_date DATE NOT NULL,
  weight_kg NUMERIC(5,3),
  length_cm NUMERIC(5,2),
  head_circumference_cm NUMERIC(5,2),
  notes TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.baby_feeding (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  baby_id UUID NOT NULL REFERENCES public.baby_profiles(id) ON DELETE CASCADE,
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  feeding_type TEXT NOT NULL CHECK (feeding_type IN ('breastfeeding','formula','combination','solids')),
  fed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  duration_minutes INTEGER,
  quantity_ml NUMERIC(6,1),
  notes TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.baby_sleep (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  baby_id UUID NOT NULL REFERENCES public.baby_profiles(id) ON DELETE CASCADE,
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  sleep_start TIMESTAMPTZ NOT NULL,
  wake_time TIMESTAMPTZ,
  duration_minutes INTEGER,
  notes TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.baby_diaper_logs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  baby_id UUID NOT NULL REFERENCES public.baby_profiles(id) ON DELETE CASCADE,
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  diaper_type TEXT NOT NULL CHECK (diaper_type IN ('wet','dirty','both')),
  logged_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  stool_observation TEXT,
  notes TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.baby_vaccinations (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  baby_id UUID NOT NULL REFERENCES public.baby_profiles(id) ON DELETE CASCADE,
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  vaccine_name TEXT NOT NULL,
  recommended_age_label TEXT NOT NULL,
  recommended_date DATE,
  completed_date DATE,
  status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','completed','missed')),
  document_id UUID REFERENCES public.medical_documents(id) ON DELETE SET NULL,
  notes TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.baby_milestones (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  baby_id UUID NOT NULL REFERENCES public.baby_profiles(id) ON DELETE CASCADE,
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  category TEXT NOT NULL CHECK (category IN ('motor','communication','social')),
  milestone_name TEXT NOT NULL,
  expected_age_range TEXT NOT NULL,
  observed_date DATE,
  status TEXT NOT NULL DEFAULT 'not_yet' CHECK (status IN ('completed','not_yet')),
  parent_notes TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ==============================================================================
-- 7. CENTRAL HEALTH TIMELINE
-- ==============================================================================
CREATE TABLE IF NOT EXISTS public.health_timeline_events (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  subject_type TEXT NOT NULL DEFAULT 'mother' CHECK (subject_type IN ('mother','baby')),
  baby_id UUID REFERENCES public.baby_profiles(id) ON DELETE SET NULL,
  stage TEXT NOT NULL,
  event_type TEXT NOT NULL,
  title TEXT NOT NULL,
  description TEXT,
  event_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  source TEXT NOT NULL DEFAULT 'app',
  related_record_id UUID,
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_timeline_user_event_at ON public.health_timeline_events(user_id, event_at DESC);

-- ==============================================================================
-- 8. PARTNER REFERRAL & PERMISSIONS
-- ==============================================================================
CREATE TABLE IF NOT EXISTS public.partner_invitations (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  mother_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  referral_code TEXT NOT NULL UNIQUE,
  token_hash TEXT NOT NULL,
  expires_at TIMESTAMPTZ NOT NULL,
  max_uses INTEGER NOT NULL DEFAULT 1,
  uses_count INTEGER NOT NULL DEFAULT 0,
  status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','used','revoked','expired')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.partner_relationships (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  mother_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  partner_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  invitation_id UUID REFERENCES public.partner_invitations(id) ON DELETE SET NULL,
  status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','approved','rejected','disconnected')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (mother_id, partner_id)
);

CREATE TABLE IF NOT EXISTS public.partner_permissions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  relationship_id UUID NOT NULL UNIQUE REFERENCES public.partner_relationships(id) ON DELETE CASCADE,
  share_pregnancy_progress BOOLEAN NOT NULL DEFAULT TRUE,
  share_appointments BOOLEAN NOT NULL DEFAULT TRUE,
  share_food_schedule BOOLEAN NOT NULL DEFAULT FALSE,
  share_nutrition_progress BOOLEAN NOT NULL DEFAULT FALSE,
  share_reminders BOOLEAN NOT NULL DEFAULT FALSE,
  share_baby_development BOOLEAN NOT NULL DEFAULT FALSE,
  -- Always false by default; explicitly blocked from automatic sharing
  share_medical_documents BOOLEAN NOT NULL DEFAULT FALSE,
  share_mental_health BOOLEAN NOT NULL DEFAULT FALSE,
  share_personal_notes BOOLEAN NOT NULL DEFAULT FALSE,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.partner_access_logs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  relationship_id UUID REFERENCES public.partner_relationships(id) ON DELETE CASCADE,
  actor_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  action TEXT NOT NULL,
  resource TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ==============================================================================
-- 9. NOTIFICATIONS, FCM & AI ASSISTANT
-- ==============================================================================
CREATE TABLE IF NOT EXISTS public.notifications (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  notification_type TEXT NOT NULL CHECK (notification_type IN ('food','medicine','appointment','symptom_checkin','followup','vaccination','baby','mood','alert','weekly_report','partner')),
  title TEXT NOT NULL,
  body TEXT NOT NULL,
  safe_lockscreen_body TEXT NOT NULL DEFAULT 'You have a MomNMe! update. Open the app to view.',
  action_options JSONB NOT NULL DEFAULT '[]'::jsonb,
  related_entity_type TEXT,
  related_entity_id UUID,
  is_read BOOLEAN NOT NULL DEFAULT FALSE,
  status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','actioned','snoozed','dismissed')),
  scheduled_for TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  snoozed_until TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_notifications_user_read ON public.notifications(user_id, is_read, scheduled_for DESC);

CREATE TABLE IF NOT EXISTS public.notification_actions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  notification_id UUID NOT NULL REFERENCES public.notifications(id) ON DELETE CASCADE,
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  action_taken TEXT NOT NULL,
  idempotency_key TEXT NOT NULL UNIQUE,
  result_summary JSONB NOT NULL DEFAULT '{}'::jsonb,
  acted_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.notification_preferences (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL UNIQUE REFERENCES public.profiles(id) ON DELETE CASCADE,
  push_enabled BOOLEAN NOT NULL DEFAULT TRUE,
  food_reminders BOOLEAN NOT NULL DEFAULT TRUE,
  medicine_reminders BOOLEAN NOT NULL DEFAULT TRUE,
  appointment_reminders BOOLEAN NOT NULL DEFAULT TRUE,
  symptom_checkins BOOLEAN NOT NULL DEFAULT TRUE,
  baby_reminders BOOLEAN NOT NULL DEFAULT TRUE,
  quiet_hours_start TEXT DEFAULT '22:00',
  quiet_hours_end TEXT DEFAULT '07:00',
  fcm_token TEXT,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.ai_conversations (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  stage TEXT NOT NULL,
  title TEXT NOT NULL DEFAULT 'MomNMe! Health Chat',
  language TEXT NOT NULL DEFAULT 'en',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.ai_messages (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  conversation_id UUID NOT NULL REFERENCES public.ai_conversations(id) ON DELETE CASCADE,
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  role TEXT NOT NULL CHECK (role IN ('user','assistant','system')),
  content TEXT NOT NULL,
  tool_calls JSONB NOT NULL DEFAULT '[]'::jsonb,
  safety_flags JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.ai_tool_logs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  conversation_id UUID REFERENCES public.ai_conversations(id) ON DELETE SET NULL,
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  tool_name TEXT NOT NULL,
  input_args JSONB NOT NULL DEFAULT '{}'::jsonb,
  status TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Outbox for reliable cross-module event handling
CREATE TABLE IF NOT EXISTS public.domain_event_outbox (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  event_type TEXT NOT NULL,
  payload JSONB NOT NULL DEFAULT '{}'::jsonb,
  processed_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.medicine_logs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  medicine_name TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('taken','not_taken','later')),
  logged_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  notes TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_medicine_logs_user_date ON public.medicine_logs(user_id, logged_at DESC);
