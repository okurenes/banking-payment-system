# Traceability Matrix — Gereksinim ↔ Test Eşlemesi

| ID | Gereksinim | Test Dosyası | Test Fonksiyon(lar)ı |
|----|------------|--------------|----------------------|
| R1 | Kullanıcı benzersiz kullanıcı adı/e-posta ile kayıt olabilmeli | test_auth.py / test_negative_cases.py / test_equivalence_partitioning.py | `test_register_new_user_returns_201`, `test_register_duplicate_username_returns_409`, `test_username_with_valid_length_is_accepted`, `test_username_shorter_than_minimum_is_rejected`, `test_well_formed_email_is_accepted`, `test_malformed_email_is_rejected`, `test_password_with_valid_length_is_accepted`, `test_password_shorter_than_minimum_is_rejected` |
| R2 | Kullanıcı giriş yapıp JWT erişim tokenı alabilmeli | test_auth.py / test_negative_cases.py | `test_login_with_correct_credentials_returns_token`, `test_get_me_with_valid_token`, `test_login_with_wrong_password_returns_401` |
| R3 | Korumalı endpoint'ler kimlik doğrulama gerektirir | test_negative_cases.py | `test_protected_endpoint_without_token_returns_401`, `test_protected_endpoint_with_invalid_token_returns_401` |
| R4 | Kullanıcı hesap açabilmeli (tip: checking/savings; para birimi: TRY/USD/EUR) | test_accounts.py / test_equivalence_partitioning.py | `test_create_account_returns_201_with_zero_balance`, `test_supported_currency_is_accepted`, `test_currency_is_case_insensitive`, `test_unsupported_currency_is_rejected`, `test_supported_account_type_is_accepted`, `test_unsupported_account_type_is_rejected` |
| R5 | Kullanıcı kendi hesaplarını listeleyebilmeli | test_accounts.py | `test_list_accounts_returns_created_account` |
| R6 | Kullanıcı hesap bakiyesini sorgulayabilmeli (tutarlı sayı formatı) | test_accounts.py | `test_get_account_balance` |
| R7 | Kullanıcı sadece kendi hesaplarına erişebilir/işlem yapabilir | test_negative_cases.py | `test_user_cannot_access_another_users_account`, `test_user_cannot_withdraw_from_another_users_account` |
| R8 | Para yatırma: tutar > 0, en fazla 2 ondalık basamak | test_transactions.py / test_negative_cases.py / test_boundary_value_analysis.py / test_equivalence_partitioning.py | `test_deposit_increases_balance`, `test_deposit_with_negative_amount_returns_422`, `test_deposit_with_zero_amount_returns_422`, `test_deposit_with_more_than_two_decimals_returns_422`, `test_deposit_amount_just_below_zero_is_rejected`, `test_deposit_amount_of_exactly_zero_is_rejected`, `test_deposit_amount_of_smallest_valid_unit_is_accepted`, `test_non_numeric_amount_is_rejected` |
| R9 | Para çekme: tutar > 0 ve bakiyeyi aşamaz | test_transactions.py / test_negative_cases.py / test_boundary_value_analysis.py | `test_withdraw_decreases_balance`, `test_withdraw_more_than_balance_returns_400`, `test_withdraw_from_nonexistent_account_returns_404`, `test_withdraw_amount_equal_to_balance_is_accepted`, `test_withdraw_amount_one_cent_over_balance_is_rejected` |
| R10 | Transfer: kaynak ve hedef hesap aynı para biriminde olmalı | test_negative_cases.py | `test_transfer_with_currency_mismatch_returns_400` |
| R11 | Transfer: aynı hesaba transfer yapılamaz | test_negative_cases.py | `test_transfer_to_same_account_returns_400` |
| R12 | Transfer: günlük çıkış limiti (10.000) aşılamaz | test_negative_cases.py / test_boundary_value_analysis.py | `test_transfer_exceeding_daily_limit_returns_400`, `test_transfer_just_below_daily_limit_is_accepted`, `test_transfer_of_exactly_daily_limit_is_accepted`, `test_transfer_one_cent_over_daily_limit_is_rejected`, `test_two_transfers_summing_to_just_over_daily_limit_is_rejected`, `test_two_transfers_summing_to_exactly_daily_limit_is_accepted` |
| R13 | Hesap dondurulabilir (sadece `active` durumdan) | test_state_transitions.py | `test_active_to_frozen_via_freeze`, `test_cannot_freeze_an_already_frozen_account`, `test_closed_account_cannot_be_frozen` |
| R14 | Hesap çözülebilir (sadece `frozen` durumdan) | test_state_transitions.py | `test_frozen_to_active_via_unfreeze`, `test_cannot_unfreeze_an_active_account`, `test_closed_account_cannot_be_unfrozen` |
| R15 | Hesap kapatılabilir (bakiye = 0, terminal durum) | test_state_transitions.py | `test_active_to_closed_via_close_with_zero_balance`, `test_frozen_to_closed_via_close_with_zero_balance`, `test_cannot_close_account_with_nonzero_balance`, `test_closed_account_cannot_be_closed_again` |
| R16 | Donmuş hesaplarda para yatırma/çekme reddedilir | test_negative_cases.py / test_state_transitions.py | `test_deposit_to_frozen_account_returns_400`, `test_withdraw_from_frozen_account_returns_400`, `test_frozen_account_rejects_deposit_and_withdraw` |
| R17 | Tüm işlemler hesap geçmişinde (transaction history) görünür | test_transactions.py | `test_transaction_history_lists_deposit` |
| R18 | Transfer karşı tarafı (hedef hesap) mevcut olmalı | test_negative_cases.py | `test_transfer_to_nonexistent_destination_returns_404` |

**Kapsam özeti:** 18/18 gereksinim en az bir testle eşleşmiştir (≥1 test per
requirement). Toplam kod kapsamı (statement coverage): **%97** (bkz. CI
coverage raporu / `htmlcov/`).
