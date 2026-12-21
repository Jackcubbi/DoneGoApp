// Privacy policy (tietosuojaseloste) for DoneGo App.
// The data controller's details live in COMPANY: an empty value is shown on
// the page as a highlighted placeholder, so missing details are easy to spot.
// Update UPDATED whenever the text changes.

export const COMPANY = {
  name: "AR One",
  businessId: "3649676-5", // Y-tunnus
  email: "info@donego.app",
};

export const UPDATED = "2026-12-21";

// Text with {name}, {businessId} or {email} gets the company value.
// Sections: { id, title, paragraphs?: [], items?: [] , after?: [] }
export const POLICY = {
  fi: {
    title: "Tietosuojaseloste",
    updated: "Päivitetty",
    intro:
      "Tässä selosteessa kerromme, mitä henkilötietoja DoneGo App -sovellus (donego.app) käsittelee, miksi ja kuinka kauan, sekä mitä oikeuksia sinulla on. Seloste perustuu EU:n yleiseen tietosuoja-asetukseen (GDPR).",
    toc: "Sisältö",
    missing: "täydennä",
    sections: [
      {
        id: "controller",
        title: "Rekisterinpitäjä",
        items: [
          "Nimi: {name}",
          "Y-tunnus: {businessId}",
          "Sähköposti: {email}",
        ],
        after: ["Tietosuojaa koskevat kysymykset ja pyynnöt voit lähettää yllä olevaan sähköpostiosoitteeseen."],
      },
      {
        id: "data",
        title: "Mitä tietoja käsittelemme",
        items: [
          "Tilitiedot: etunimi, sukunimi, sähköpostiosoite, puhelinnumero (vapaaehtoinen), profiilikuva (vapaaehtoinen), rooli (esim. työntekijä tai toiminimi) ja salasana. Salasana tallennetaan vain suojattuna tiivisteenä (bcrypt), eikä kukaan näe sitä selväkielisenä.",
          "Yritystiedot, jos annat ne asetuksissa: yrityksen nimi, Y-tunnus, ALV-tunnus, osoite, tilinumero (IBAN), työnantaja tai laskutuspalvelu.",
          "Työtiedot, jotka itse syötät: projektit (nimi, osoite, pääurakoitsija, työnantaja, tunti- ja neliöhinnat), viikkoraportit, työrivit (päivä, tunnit, neliöt, kohteet, työkoodi) ja omat työkoodit.",
          "Tekniset tiedot: palvelimen lokit (IP-osoite, selaimen tiedot, aikaleimat ja pyydetyt osoitteet), joita syntyy jokaisesta palvelimelle tehdystä pyynnöstä.",
          "Tietoturvaloki: epäonnistuneet kirjautumisyritykset (sähköpostiosoite, IP-osoite ja aika) säilytetään 30 päivää ja ylläpidon toimenpiteet 12 kuukautta väärinkäytösten estämiseksi (oikeutettu etu).",
          "Yritykset: kun liityt yritykseen, yritys näkee nimesi, sähköpostisi ja raportit, jotka lähetät sen projekteihin hyväksyttäviksi. Luonnoksia ja omia projektejasi yritys ei näe. Pääurakoitsija näkee aliurakoitsijan välittämät tunnit ja tekijöiden nimet ilman hintoja. Hyväksytyt raportit säilyvät yrityksellä palkanmaksun ja laskutuksen kirjanpitona myös, jos eroat yrityksestä tai poistat tilisi (oikeutettu etu ja kirjanpitovelvollisuus).",
          "Yrityshaku: yrityksen nimi ja Y-tunnus löytyvät sovelluksen yrityshausta, kun yritys sallii liittymisen. Jos olet työntekijä, kevytyrittäjä tai freelancer, yritysten työnjohtajat voivat löytää nimesi ja roolisi sekä peitetyn sähköpostiosoitteen kutsuakseen sinut. Voit kytkeä tämän pois Asetuksissa (Yritykset). Liityt yritykseen vain hyväksymällä kutsun.",
          "Tukiviestit: tukeen lähettämäsi viestit ja kuvakaappaukset näkyvät palvelun ylläpidolle. Suljetut tiketit poistetaan 24 kuukauden kuluttua viimeisestä viestistä, ja kaikki tikettisi poistetaan tilin poiston yhteydessä.",
        ],
        after: [
          "Työtiedot voivat sisältää muiden henkilöiden tai yritysten tietoja, kuten työmaan osoitteen tai työnantajan nimen. Syötä vain tietoja, joita tarvitset raportointiin.",
        ],
      },
      {
        id: "purpose",
        title: "Käyttötarkoitus ja oikeusperuste",
        items: [
          "Palvelun tarjoaminen: tilin luominen, kirjautuminen, työtietojen tallentaminen, tilastot ja PDF-raporttien luominen. Peruste: sopimus eli palvelun käyttöehdot (GDPR 6 artikla 1 b).",
          "Tietoturva ja väärinkäytösten estäminen palvelimen lokien avulla. Peruste: oikeutettu etu (GDPR 6 artikla 1 f).",
          "Lakisääteiset velvoitteet, esimerkiksi viranomaisten pyynnöt. Peruste: lakisääteinen velvoite (GDPR 6 artikla 1 c).",
        ],
        after: [
          "Emme myy tietojasi, emme käytä niitä mainontaan emmekä tee niiden perusteella automaattisia päätöksiä tai profilointia.",
        ],
      },
      {
        id: "processors",
        title: "Palveluntarjoajat ja tietojen sijainti",
        paragraphs: [
          "Käytämme seuraavia palveluntarjoajia, jotka käsittelevät tietoja puolestamme ja vain meidän ohjeidemme mukaan:",
        ],
        items: [
          "Loginet (Suomi): verkkopalvelin, joka ajaa sovellusta ja tallentaa palvelimen lokit.",
          "Neon (Neon Inc. / Databricks): tietokanta, jossa tili- ja työtiedot säilytetään. Tietokanta sijaitsee EU:ssa, Frankfurtissa (AWS eu-central-1).",
          "DeepL SE (Saksa): kun luot PDF-raportin, raportin kohteet-kentän ja omien työkoodien muut kuin suomenkieliset tekstit voidaan kääntää suomeksi. Käännettävä teksti lähetetään DeepL:lle; nimeäsi tai yhteystietojasi ei lähetetä.",
        ],
        after: [
          "Tiedot säilytetään EU:ssa. Neon on yhdysvaltalaisen yhtiön palvelu; mahdolliset tietojen siirrot EU:n ulkopuolelle suojataan EU:n vakiosopimuslausekkeilla tai EU–USA-tietosuojakehyksellä.",
          "Kun lataat tai lähetät PDF-raportin, päätät itse, kenelle sen annat (esimerkiksi työnantajalle). Emme lähetä raportteja kenellekään puolestasi.",
        ],
      },
      {
        id: "retention",
        title: "Säilytysaika",
        items: [
          "Tili- ja työtiedot säilytetään niin kauan kuin tilisi on olemassa. Voit poistaa projekteja, raportteja ja työkoodeja itse sovelluksessa milloin tahansa.",
          "Voit poistaa tilisi itse kohdassa Asetukset: tili ja kaikki siihen liittyvät tiedot poistetaan heti. Jos pyydät poistoa sähköpostilla, poistamme tiedot 30 päivän kuluessa. Varmuuskopioista tiedot poistuvat tavallisen varmuuskopiokierron mukana.",
          "Palvelimen lokit säilytetään rajoitetun ajan tietoturvaa varten, ja ne poistetaan automaattisesti.",
        ],
      },
      {
        id: "storage",
        title: "Selaimeen tallennettavat tiedot (evästeet)",
        paragraphs: [
          "DoneGo App ei käytä evästeitä, analytiikkaa eikä seurantaa. Selaimesi paikalliseen tallennustilaan (localStorage) tallennetaan vain:",
        ],
        items: [
          "kirjautumistunniste, jotta pysyt kirjautuneena (voimassa enintään 7 päivää, tai 14 päivää, jos valitset \"Muista minut\")",
          "valitsemasi kieli",
        ],
        after: [
          "Lisäksi sovellus tallentaa omat tiedostonsa selaimen välimuistiin, jotta se toimii nopeasti ja voidaan asentaa sovellukseksi. Nämä ovat välttämättömiä palvelun toiminnalle, eivätkä ne vaadi suostumusta. Uloskirjautuminen poistaa kirjautumistunnisteen.",
        ],
      },
      {
        id: "security",
        title: "Tietoturva",
        paragraphs: [
          "Kaikki liikenne sovelluksen, palvelimen ja tietokannan välillä on salattu (HTTPS/TLS). Salasanat tallennetaan vain tiivisteinä. Jokainen käyttäjä näkee vain omat tietonsa, ja pääsy palvelimelle ja tietokantaan on rajattu ylläpitäjiin.",
          "Palvelun ylläpitäjä näkee käyttäjien tilitiedot ja määrät (esim. projektien ja raporttien lukumäärän), mutta ei raporttien tai projektien sisältöä. Ylläpidon toimenpiteet kirjataan lokiin.",
        ],
      },
      {
        id: "rights",
        title: "Oikeutesi",
        paragraphs: ["Sinulla on oikeus:"],
        items: [
          "saada pääsy tietoihisi ja saada kopio niistä",
          "pyytää virheellisten tietojen oikaisemista",
          "pyytää tietojesi poistamista (tilin poisto)",
          "saada tietosi koneluettavassa muodossa (siirto-oikeus)",
          "pyytää käsittelyn rajoittamista tai vastustaa oikeutettuun etuun perustuvaa käsittelyä",
        ],
        after: [
          "Voit ladata kaikki tietosi tai poistaa tilisi itse kohdassa Asetukset → Tietosuoja ja tili.",
          "Muut pyynnöt voit lähettää osoitteeseen {email} siitä sähköpostiosoitteesta, jolla olet rekisteröitynyt. Vastaamme kuukauden kuluessa.",
          "Jos katsot, että tietojasi käsitellään lainvastaisesti, voit tehdä valituksen tietosuojavaltuutetun toimistolle (tietosuoja.fi).",
        ],
      },
      {
        id: "children",
        title: "Lapset",
        paragraphs: [
          "Palvelu on tarkoitettu työtä tekeville aikuisille. Emme kerää tietoisesti alle 16-vuotiaiden tietoja.",
        ],
      },
      {
        id: "changes",
        title: "Muutokset",
        paragraphs: [
          "Voimme päivittää tätä selostetta, kun palvelu tai lainsäädäntö muuttuu. Uusin versio on aina tällä sivulla, ja päivityspäivä näkyy sivun alussa. Kerromme merkittävistä muutoksista sovelluksessa.",
        ],
      },
    ],
  },

  en: {
    title: "Privacy Policy",
    updated: "Last updated",
    intro:
      "This policy explains what personal data DoneGo App (donego.app) processes, why and for how long, and what rights you have. It is based on the EU General Data Protection Regulation (GDPR).",
    toc: "Contents",
    missing: "to be added",
    sections: [
      {
        id: "controller",
        title: "Data controller",
        items: [
          "Name: {name}",
          "Business ID: {businessId}",
          "Email: {email}",
        ],
        after: ["Send any privacy questions or requests to the email address above."],
      },
      {
        id: "data",
        title: "What data we process",
        items: [
          "Account data: first name, last name, email address, phone number (optional), profile photo (optional), role (e.g. employee or self-employed) and password. The password is stored only as a secure hash (bcrypt), so nobody can read it.",
          "Business details, if you enter them in Settings: company name, business ID (Y-tunnus), VAT number, address, bank account (IBAN), employer or invoicing service.",
          "Work data you enter yourself: projects (name, address, main contractor, employer, hourly and per-m² prices), weekly reports, work entries (day, hours, square metres, objects, work code) and your work codes.",
          "Technical data: server logs (IP address, browser details, timestamps and requested addresses), created for every request to the server.",
          "Security log: failed sign-in attempts (email address, IP address and time) are kept for 30 days and administrator actions for 12 months, to prevent abuse (legitimate interest).",
          "Firms: when you join a firm, the firm sees your name, email and the reports you submit on its projects for approval. It does not see drafts or your own projects. A main contractor sees the hours forwarded by its subcontractor and the workers' names, without prices. Approved reports stay with the firm as payroll and billing records even if you leave the firm or delete your account (legitimate interest and bookkeeping obligation).",
          "Firm search: a firm's name and business ID can be found in the app's firm search while the firm allows joining. If you are an employee, light entrepreneur or freelancer, firm managers can find your name and role and a masked email address in order to invite you. You can turn this off in Settings (Firms). You join a firm only by accepting an invite.",
          "Support messages: the messages and screenshots you send to support are visible to the service administrator. Closed tickets are deleted 24 months after the last message, and all your tickets are deleted with your account.",
        ],
        after: [
          "Work data may include information about other people or companies, such as a site address or an employer's name. Only enter what you need for your reports.",
        ],
      },
      {
        id: "purpose",
        title: "Purposes and legal basis",
        items: [
          "Providing the service: creating your account, signing in, saving work data, statistics and PDF reports. Basis: contract, i.e. the terms of use of the service (GDPR Art. 6(1)(b)).",
          "Security and preventing misuse, using server logs. Basis: legitimate interest (GDPR Art. 6(1)(f)).",
          "Legal obligations, such as requests from authorities. Basis: legal obligation (GDPR Art. 6(1)(c)).",
        ],
        after: [
          "We do not sell your data, use it for advertising, or make automated decisions or profiles based on it.",
        ],
      },
      {
        id: "processors",
        title: "Service providers and data location",
        paragraphs: [
          "We use these service providers, who process data on our behalf and only on our instructions:",
        ],
        items: [
          "Loginet (Finland): the web server that runs the app and stores the server logs.",
          "Neon (Neon Inc. / Databricks): the database that holds account and work data. The database is in the EU, in Frankfurt (AWS eu-central-1).",
          "DeepL SE (Germany): when you create a PDF report, non-Finnish text in the report's objects field and in your work codes may be translated into Finnish. Only the text to translate is sent to DeepL, never your name or contact details.",
        ],
        after: [
          "Your data is stored in the EU. Neon is run by a US company; any transfer outside the EU is protected by the EU Standard Contractual Clauses or the EU–US Data Privacy Framework.",
          "When you download or send a PDF report, you decide who receives it (for example, your employer). We never send reports to anyone for you.",
        ],
      },
      {
        id: "retention",
        title: "How long we keep data",
        items: [
          "Account and work data are kept for as long as your account exists. You can delete projects, reports and work codes yourself in the app at any time.",
          "You can delete your account yourself under Settings: the account and all data linked to it are deleted immediately. If you ask us by email, we delete it within 30 days. Copies in backups disappear in the normal backup cycle.",
          "Server logs are kept for a limited time for security and then deleted automatically.",
        ],
      },
      {
        id: "storage",
        title: "Data stored in your browser (cookies)",
        paragraphs: [
          "DoneGo App uses no cookies, analytics or tracking. Your browser's local storage (localStorage) holds only:",
        ],
        items: [
          "a sign-in token, so you stay signed in (valid for up to 7 days, or 14 days if you choose \"Remember me\")",
          "your chosen language",
        ],
        after: [
          "The app also keeps its own files in the browser cache so it loads fast and can be installed as an app. These are strictly necessary for the service and need no consent. Signing out removes the sign-in token.",
        ],
      },
      {
        id: "security",
        title: "Security",
        paragraphs: [
          "All traffic between the app, the server and the database is encrypted (HTTPS/TLS). Passwords are stored only as hashes. Each user sees only their own data, and access to the server and database is limited to administrators.",
          "The service administrator can see account details and counts (such as the number of projects and reports), but not the contents of reports or projects. Administrator actions are logged.",
        ],
      },
      {
        id: "rights",
        title: "Your rights",
        paragraphs: ["You have the right to:"],
        items: [
          "access your data and get a copy of it",
          "have incorrect data corrected",
          "have your data deleted (account deletion)",
          "receive your data in a machine-readable format (portability)",
          "restrict processing, or object to processing based on legitimate interest",
        ],
        after: [
          "You can download all your data or delete your account yourself under Settings → Privacy and account.",
          "For other requests, write to {email} from the email address you registered with. We reply within one month.",
          "If you believe your data is processed unlawfully, you can complain to the Finnish Data Protection Ombudsman (tietosuoja.fi/en).",
        ],
      },
      {
        id: "children",
        title: "Children",
        paragraphs: [
          "The service is meant for working adults. We do not knowingly collect data from children under 16.",
        ],
      },
      {
        id: "changes",
        title: "Changes",
        paragraphs: [
          "We may update this policy when the service or the law changes. The latest version is always on this page, with its date at the top. We will tell you about significant changes in the app.",
        ],
      },
    ],
  },
};
