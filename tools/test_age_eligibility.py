"""Regression fixtures for check_post age preflight; run python3 tools/test_age_eligibility.py."""
from check_post import check_age_eligibility

def check(lang, text, prompt=""):
    return check_age_eligibility({"hero_image":{"prompt":prompt}}, text, lang)
good = {
'en': "Declan, 15, and Esme, 16, study.\n\nBefore they registered, their mother reviewed and agreed to the Terms and gave permission.\n\nSeparately both accepted Supervision.",
'ar': "ديكلان، 15 عامًا، وإزمي، 16 عامًا.\n\nقبل تسجيلهما راجعت أمّهما شروط الاستخدام ووافقت عليها ومنحتهما الإذن.\n\nوبشكل منفصل قبل كلاهما طلب الإشراف.",
'es': "Declan, de 15 años, y Esme, de 16 años.\n\nAntes de registrarse, su madre revisó las condiciones, las aceptó y les dio permiso.\n\nPor separado ambos aceptaron la solicitud de supervisión.",
'fr': "Declan, 15 ans, et Esme, 16 ans.\n\nAvant leur inscription, leur mère a lu les conditions, les a acceptées et leur a donné son autorisation.\n\nSéparément, tous deux ont accepté Supervision.",
'de': "Declan, 15, und Esme, 16.\n\nBevor sie sich anmeldeten, ging ihre Mutter die Nutzungsbedingungen durch, stimmte ihnen zu und erlaubte ihnen die Nutzung.\n\nUnabhängig davon nahmen beide die Anfrage zur Supervision an.",
}
bad = {
'en':"Esme, 12, opened an account.",
'ar':"إزمي، 12 عامًا، أنشأت حسابًا.",
'es':"Esme, de 12 años, abrió una cuenta.",
'fr':"Esme, 12 ans, a ouvert un compte.",
'de':"Esme, 12, bekam ein Konto.",
}
for lang in good:
    assert not check(lang, good[lang], "A fictional 16-year-old girl."), (lang,check(lang,good[lang]))
    assert check(lang, bad[lang]), lang
    assert check(lang, good[lang], "A fictional 12-year-old girl."), lang
    assert check(lang, good[lang].split("\n\n")[0], "A fictional 16-year-old girl."), lang
    assert check(lang,good[lang].rsplit("\n\n",1)[0]+"\n\nSupervision."),lang
assert not check("en","The service is not available to children under 15; 15–17 year olds need permission.")
assert not check("en","The course lasted 12 weeks. A 32-year-old learner signed up.")
assert check("en","A group of 10–12-year-olds opened accounts.")
print("PASS: five positive, five explicit-age negative, five image-prompt negative, five consent negative, five Supervision negative, two no-depiction/adult fixtures plus age range (28).")
