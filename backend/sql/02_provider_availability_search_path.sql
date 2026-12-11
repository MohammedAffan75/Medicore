ALTER FUNCTION healthcare.calculate_patient_age(DATE)
    SET search_path = healthcare, public;
ALTER FUNCTION healthcare.get_outstanding_balance(UUID)
    SET search_path = healthcare, public;
ALTER FUNCTION healthcare.is_provider_available(UUID, DATE, TIME, TIME)
    SET search_path = healthcare, public;

ALTER FUNCTION healthcare.trg_func_update_invoice_status()
    SET search_path = healthcare, public;
ALTER FUNCTION healthcare.trg_func_prevent_double_booking()
    SET search_path = healthcare, public;
ALTER FUNCTION healthcare.trg_func_audit_patient_updates()
    SET search_path = healthcare, public;

ALTER PROCEDURE healthcare.schedule_appointment(UUID, UUID, UUID, DATE, TIME, TIME, TEXT)
    SET search_path = healthcare, public;
ALTER PROCEDURE healthcare.process_payment(UUID, NUMERIC, VARCHAR, VARCHAR)
    SET search_path = healthcare, public;
