// Common questions shown before a new support ticket. `step` links to /guide#step-N.
// lv and et use the English answers.

export const FAQ = {
  fi: [
    { q: "Miten teen viikkoraportin?", a: "Avaa projekti ja valitse \"Uusi raportti\". Lisää päiville tunnit, m² ja työkoodi ja tallenna.", step: 5 },
    { q: "Miten saan raportin PDF-tiedostona?", a: "Avaa tallennettu raportti ja valitse \"Lataa PDF\". Voit myös lähettää raportin suoraan samalta sivulta.", step: 6 },
    { q: "Miten lisään oman työkoodin?", a: "Avaa Työkoodit-välilehti ja lisää koodi ja kuvaus. Koodi näkyy heti raporttien valinnoissa.", step: 7 },
    { q: "Miten luon projektin?", a: "Valitse + ja \"Uusi projekti\". Anna nimi ja halutessasi osoite, pääurakoitsija ja hinnat.", step: 4 },
    { q: "Miten käytän sovellusta toisella laitteella?", a: "Avaa donego.app ja kirjaudu samalla sähköpostilla ja salasanalla. Projektit ja raportit ovat samat kaikilla laitteilla.", step: 3 },
    { q: "Miten vaihdan nimen, roolin tai salasanan?", a: "Avaa Asetukset profiilikortista (tietokoneella) tai Profiili-valikosta (puhelimessa).", step: null },
  ],
  en: [
    { q: "How do I make a weekly report?", a: "Open a project and choose \"New report\". Add hours, m² and a work code for each day, then save.", step: 5 },
    { q: "How do I get a report as a PDF?", a: "Open a saved report and choose \"Download PDF\". You can also send the report from the same page.", step: 6 },
    { q: "How do I add my own work code?", a: "Open the Work codes tab and add a code and description. It appears in reports right away.", step: 7 },
    { q: "How do I create a project?", a: "Tap + and \"New project\". Give it a name and, if you like, an address, main contractor and prices.", step: 4 },
    { q: "How do I use the app on another device?", a: "Open donego.app and sign in with the same email and password. Your projects and reports are the same on every device.", step: 3 },
    { q: "How do I change my name, role or password?", a: "Open Settings from the profile card (computer) or the Profile menu (phone).", step: null },
  ],
  ru: [
    { q: "Как сделать недельный отчёт?", a: "Откройте проект и выберите «Новый отчёт». Добавьте часы, м² и код работы по дням и сохраните.", step: 5 },
    { q: "Как получить отчёт в PDF?", a: "Откройте сохранённый отчёт и выберите «Скачать PDF». Там же можно отправить отчёт.", step: 6 },
    { q: "Как добавить свой код работы?", a: "Откройте вкладку «Коды работ» и добавьте код и описание. Он сразу появится в отчётах.", step: 7 },
    { q: "Как создать проект?", a: "Нажмите + и «Новый проект». Укажите название и при желании адрес, генподрядчика и цены.", step: 4 },
    { q: "Как пользоваться приложением на другом устройстве?", a: "Откройте donego.app и войдите с тем же email и паролем. Проекты и отчёты одинаковы на всех устройствах.", step: 3 },
    { q: "Как изменить имя, роль или пароль?", a: "Откройте «Настройки» из карточки профиля (компьютер) или меню «Профиль» (телефон).", step: null },
  ],
};

export const faqFor = (locale) => FAQ[locale] ?? FAQ.en;
