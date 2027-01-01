-- ==============================================================================
-- MomNMe! — Supabase Row Level Security (RLS), Storage & Realtime Policies
-- ==============================================================================

-- Auto-create profile row when a new auth.users record is created
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
BEGIN
  INSERT INTO public.profiles (id, email, phone, full_name)
  VALUES (
    NEW.id,
    NEW.email,
    NEW.phone,
    COALESCE(NEW.raw_user_meta_data->>'full_name', '')
  )
  ON CONFLICT (id) DO NOTHING;

  INSERT INTO public.user_preferences (user_id) VALUES (NEW.id) ON CONFLICT (user_id) DO NOTHING;
  INSERT INTO public.user_settings (user_id) VALUES (NEW.id) ON CONFLICT (user_id) DO NOTHING;
  INSERT INTO public.notification_preferences (user_id) VALUES (NEW.id) ON CONFLICT (user_id) DO NOTHING;
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();

-- Helper: check if authenticated user is an approved partner with a specific permission
CREATE OR REPLACE FUNCTION public.partner_has_permission(target_mother_id UUID, perm_column TEXT)
RETURNS BOOLEAN LANGUAGE plpgsql SECURITY DEFINER STABLE AS $$
DECLARE
  allowed BOOLEAN := FALSE;
BEGIN
  SELECT CASE perm_column
    WHEN 'pregnancy_progress' THEN pp.share_pregnancy_progress
    WHEN 'appointments' THEN pp.share_appointments
    WHEN 'food_schedule' THEN pp.share_food_schedule
    WHEN 'nutrition_progress' THEN pp.share_nutrition_progress
    WHEN 'reminders' THEN pp.share_reminders
    WHEN 'baby_development' THEN pp.share_baby_development
    ELSE FALSE
  END INTO allowed
  FROM public.partner_relationships pr
  JOIN public.partner_permissions pp ON pp.relationship_id = pr.id
  WHERE pr.mother_id = target_mother_id
    AND pr.partner_id = auth.uid()
    AND pr.status = 'approved'
  LIMIT 1;

  RETURN COALESCE(allowed, FALSE);
END;
$$;

-- Enable RLS on all sensitive user tables
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.user_preferences ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.user_settings ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.emergency_contacts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.maternal_stages ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.pregnancy_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.postpartum_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.menstrual_cycles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.menstrual_symptoms ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.health_measurements ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.health_goals ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.nutrition_goals ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.meal_plans ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.meal_plan_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.food_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.food_replacements ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.nutrition_weekly_reports ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.symptom_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.symptom_assessments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.health_alerts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.medical_documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.document_extractions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.consultations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.prescriptions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.appointments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.followup_tasks ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.doctor_summaries ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.mother_recovery ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.mother_mood ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.mother_sleep ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.breastfeeding_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.baby_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.baby_growth ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.baby_feeding ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.baby_sleep ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.baby_diaper_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.baby_vaccinations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.baby_milestones ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.health_timeline_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.partner_invitations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.partner_relationships ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.partner_permissions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.partner_access_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notification_actions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notification_preferences ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ai_conversations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ai_messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ai_tool_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.domain_event_outbox ENABLE ROW LEVEL SECURITY;

-- Reference catalogs are read-only for authenticated users
ALTER TABLE public.food_catalog ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.food_nutrients ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.warning_rules ENABLE ROW LEVEL SECURITY;

CREATE POLICY "food_catalog_read" ON public.food_catalog FOR SELECT USING (TRUE);
CREATE POLICY "food_nutrients_read" ON public.food_nutrients FOR SELECT USING (TRUE);
CREATE POLICY "warning_rules_read" ON public.warning_rules FOR SELECT USING (is_active = TRUE);

-- Profiles: own read/write only
CREATE POLICY "profiles_own" ON public.profiles FOR ALL USING (id = auth.uid()) WITH CHECK (id = auth.uid());

-- Standard owner-only policies
DO $$
DECLARE
  tbl TEXT;
  owner_tables TEXT[] := ARRAY[
    'user_preferences','user_settings','emergency_contacts','maternal_stages',
    'postpartum_profiles','menstrual_cycles','menstrual_symptoms',
    'health_measurements','health_goals','nutrition_goals','food_logs',
    'food_replacements','symptom_records','symptom_assessments','health_alerts',
    'medical_documents','document_extractions','consultations','prescriptions',
    'followup_tasks','doctor_summaries','mother_recovery','mother_mood',
    'mother_sleep','breastfeeding_logs','baby_growth','baby_feeding','baby_sleep',
    'baby_diaper_logs','baby_vaccinations','health_timeline_events',
    'notification_actions','notification_preferences','ai_conversations',
    'ai_messages','ai_tool_logs','domain_event_outbox'
  ];
BEGIN
  FOREACH tbl IN ARRAY owner_tables LOOP
    EXECUTE format('CREATE POLICY "%I_owner_all" ON public.%I FOR ALL USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());', tbl, tbl);
  END LOOP;
END $$;

-- Partner-shareable tables (mother owns all; approved partner has SELECT only if permitted)
CREATE POLICY "pregnancy_owner" ON public.pregnancy_profiles FOR ALL USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());
CREATE POLICY "pregnancy_partner_read" ON public.pregnancy_profiles FOR SELECT USING (public.partner_has_permission(user_id, 'pregnancy_progress'));

CREATE POLICY "appointments_owner" ON public.appointments FOR ALL USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());
CREATE POLICY "appointments_partner_read" ON public.appointments FOR SELECT USING (public.partner_has_permission(user_id, 'appointments'));

CREATE POLICY "meal_plans_owner" ON public.meal_plans FOR ALL USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());
CREATE POLICY "meal_plans_partner_read" ON public.meal_plans FOR SELECT USING (public.partner_has_permission(user_id, 'food_schedule'));

CREATE POLICY "meal_plan_items_owner" ON public.meal_plan_items FOR ALL USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());
CREATE POLICY "meal_plan_items_partner_read" ON public.meal_plan_items FOR SELECT USING (public.partner_has_permission(user_id, 'food_schedule'));

CREATE POLICY "nutrition_reports_owner" ON public.nutrition_weekly_reports FOR ALL USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());
CREATE POLICY "nutrition_reports_partner_read" ON public.nutrition_weekly_reports FOR SELECT USING (public.partner_has_permission(user_id, 'nutrition_progress'));

CREATE POLICY "baby_profiles_owner" ON public.baby_profiles FOR ALL USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());
CREATE POLICY "baby_profiles_partner_read" ON public.baby_profiles FOR SELECT USING (public.partner_has_permission(user_id, 'baby_development'));

CREATE POLICY "baby_milestones_owner" ON public.baby_milestones FOR ALL USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());
CREATE POLICY "baby_milestones_partner_read" ON public.baby_milestones FOR SELECT USING (public.partner_has_permission(user_id, 'baby_development'));

CREATE POLICY "notifications_owner" ON public.notifications FOR ALL USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());
CREATE POLICY "notifications_partner_read" ON public.notifications FOR SELECT USING (
  notification_type IN ('appointment','food','vaccination') AND public.partner_has_permission(user_id, 'reminders')
);

-- Partner invitations & relationships
CREATE POLICY "invitations_mother_all" ON public.partner_invitations FOR ALL USING (mother_id = auth.uid()) WITH CHECK (mother_id = auth.uid());
CREATE POLICY "relationships_select" ON public.partner_relationships FOR SELECT USING (mother_id = auth.uid() OR partner_id = auth.uid());
CREATE POLICY "relationships_mother_update" ON public.partner_relationships FOR UPDATE USING (mother_id = auth.uid());
CREATE POLICY "relationships_mother_delete" ON public.partner_relationships FOR DELETE USING (mother_id = auth.uid());

CREATE POLICY "permissions_select" ON public.partner_permissions FOR SELECT USING (
  EXISTS (SELECT 1 FROM public.partner_relationships pr WHERE pr.id = relationship_id AND (pr.mother_id = auth.uid() OR pr.partner_id = auth.uid()))
);
CREATE POLICY "permissions_mother_manage" ON public.partner_permissions FOR ALL USING (
  EXISTS (SELECT 1 FROM public.partner_relationships pr WHERE pr.id = relationship_id AND pr.mother_id = auth.uid())
);

CREATE POLICY "partner_logs_select" ON public.partner_access_logs FOR SELECT USING (
  EXISTS (SELECT 1 FROM public.partner_relationships pr WHERE pr.id = relationship_id AND pr.mother_id = auth.uid())
);

-- Private Supabase Storage bucket for medical documents
INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES (
  'medical-documents',
  'medical-documents',
  FALSE,
  15728640,
  ARRAY['application/pdf','image/jpeg','image/png','image/webp','audio/webm','audio/mpeg','audio/wav']
)
ON CONFLICT (id) DO NOTHING;

-- Storage objects scoped strictly to user's folder `<user_id>/...`
CREATE POLICY "medical_docs_select_own" ON storage.objects FOR SELECT USING (
  bucket_id = 'medical-documents' AND (storage.foldername(name))[1] = auth.uid()::text
);
CREATE POLICY "medical_docs_insert_own" ON storage.objects FOR INSERT WITH CHECK (
  bucket_id = 'medical-documents' AND (storage.foldername(name))[1] = auth.uid()::text
);
CREATE POLICY "medical_docs_delete_own" ON storage.objects FOR DELETE USING (
  bucket_id = 'medical-documents' AND (storage.foldername(name))[1] = auth.uid()::text
);

-- Realtime publications for live dashboard & notification updates
ALTER PUBLICATION supabase_realtime ADD TABLE public.notifications;
ALTER PUBLICATION supabase_realtime ADD TABLE public.food_logs;
ALTER PUBLICATION supabase_realtime ADD TABLE public.appointments;
ALTER PUBLICATION supabase_realtime ADD TABLE public.health_alerts;
ALTER PUBLICATION supabase_realtime ADD TABLE public.health_timeline_events;
