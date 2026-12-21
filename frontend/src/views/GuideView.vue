<template>
  <div class="guide-page">
    <div class="guide-wrap">
      <!-- Header -->
      <div class="guide-header">
        <RouterLink to="/" class="back-link">
          <ArrowLeftIcon :size="20" />
          <span>Back to Home</span>
        </RouterLink>
        <h1 class="guide-header__title">User Guide</h1>
        <p class="guide-header__sub">Step-by-step instructions for DoneGo</p>

        <!-- EN / FI tab switcher -->
        <div class="guide-tabs">
          <button
            class="guide-tab"
            :class="{ 'guide-tab--active': lang === 'en' }"
            @click="lang = 'en'"
          >
            🇬🇧 English
          </button>
          <button
            class="guide-tab"
            :class="{ 'guide-tab--active': lang === 'fi' }"
            @click="lang = 'fi'"
          >
            🇫🇮 Suomi
          </button>
          <button
            class="guide-tab"
            :class="{ 'guide-tab--active': lang === 'ru' }"
            @click="lang = 'ru'"
          >
            🇷🇺 Русский
          </button>
        </div>
      </div>

      <!-- Steps -->
      <div class="guide-steps">
        <div v-for="step in steps[lang]" :id="`step-${step.number}`" :key="step.number" class="guide-step">
          <div class="guide-step__meta">
            <span class="guide-step__num">{{ step.number }}</span>
            <div>
              <h2 class="guide-step__title">{{ step.title }}</h2>
              <p class="guide-step__sub">{{ step.subtitle }}</p>
            </div>
          </div>

          <div class="guide-step__body">
            <ol class="guide-step__list">
              <li
                v-for="(item, i) in step.instructions"
                :key="i"
                class="guide-step__item"
                v-html="item"
              />
            </ol>

            <div class="guide-screenshot">
              <img
                :src="`/images/guide/${lang}-${SHOTS[step.number - 1]}.webp`"
                :alt="step.imgLabel"
                class="guide-screenshot__img"
                width="390"
                height="844"
                loading="lazy"
              />
            </div>
          </div>
        </div>
      </div>

      <!-- Footer CTA -->
      <div class="guide-footer">
        <RouterLink to="/register" class="btn btn--primary btn--lg">
          {{
            lang === "fi"
              ? "Luo tili ilmaiseksi"
              : lang === "ru"
                ? "Создать аккаунт бесплатно"
                : "Create your free account"
          }}
        </RouterLink>
        <RouterLink to="/" class="btn btn--ghost-dark btn--lg">
          {{
            lang === "fi"
              ? "Takaisin etusivulle"
              : lang === "ru"
                ? "На главную"
                : "Back to Home"
          }}
        </RouterLink>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { ArrowLeftIcon } from "lucide-vue-next";

// Phone screenshots in public/images/guide/<lang>-<name>.webp, one per step
const SHOTS = ["install", "register", "login", "project", "report-edit", "report-view", "workcodes", "stats"];

// Default to app locale if set, fallback to 'en'
const saved = localStorage.getItem("locale") || "en";
const lang = ref(["en", "fi", "ru"].includes(saved) ? saved : "en");

const steps = {
  en: [
    {
      number: 1,
      title: "Install the App",
      subtitle: "Add DoneGo to your home screen for the best experience",
      imgLabel: "Landing page — Install App button",
      instructions: [
        'Open <strong><a href="https://donego.app" target="_blank">donego.app</a></strong> in Chrome (Android) or Safari (iOS).',
        'Tap the <strong>"Install App"</strong> button on the landing page.',
        '<strong>Android / Chrome:</strong> A native install dialog appears — tap <em>"Install"</em>.',
        '<strong>iPhone / Safari:</strong> Tap the <em>Share</em> icon (box with arrow) → <em>"Add to Home Screen"</em> → <em>"Add"</em>.',
        "The DoneGo icon will appear on your home screen. Open it to launch the app in fullscreen mode.",
      ],
    },
    {
      number: 2,
      title: "Create an Account",
      subtitle: "Register to start tracking your work",
      imgLabel: "Registration form",
      instructions: [
        'On the landing page tap <strong>"Create Account"</strong>, or open <code>/register</code> in the browser.',
        "Choose your <strong>role</strong>: employee, self-employed, light entrepreneur, freelancer or company. You can change it later in your profile.",
        "Enter your <strong>First Name</strong> and <strong>Last Name</strong>.",
        "Enter your <strong>Email address</strong> — this is your login identifier.",
        "Optionally add your <strong>Phone number</strong>.",
        "Choose a <strong>Password</strong> (minimum 6 characters).",
        'Tap <strong>"Create Account"</strong>. You will be logged in and redirected to the Dashboard.',
      ],
    },
    {
      number: 3,
      title: "Sign In",
      subtitle: "Log in to your existing account",
      imgLabel: "Login form",
      instructions: [
        'Open the app and tap <strong>"Sign In"</strong> on the landing page, or navigate to <code>/login</code>.',
        "Enter your <strong>Email</strong> and <strong>Password</strong>.",
        'Check <strong>"Remember me"</strong> to stay signed in on this device.',
        'Tap <strong>"Sign In"</strong>.',
      ],
    },
    {
      number: 4,
      title: "Create a Project",
      subtitle: "Projects organise your reports and track earnings",
      imgLabel: "New project form",
      instructions: [
        'From the Dashboard tap <strong>"New Project"</strong> in the top navigation, or the <em>"+"</em> card.',
        "Enter a <strong>Project Name</strong> (required).",
        "Optionally add a <strong>Project Code</strong> (e.g. PRJ-001) and <strong>Client Name</strong>.",
        "Set an <strong>Hourly Rate (€/h)</strong> to estimate earnings from logged hours.",
        "Set an <strong>Area Rate (€/m²)</strong> to estimate earnings from completed square metres.",
        'Tap <strong>"Save"</strong>. The project appears on your Dashboard.',
      ],
    },
    {
      number: 5,
      title: "Create a Work Report",
      subtitle: "Log your weekly hours and area per work code",
      imgLabel: "Report edit form with work entry rows",
      instructions: [
        "Open a project from the Dashboard.",
        'Tap <strong>"New Report"</strong>.',
        'Check the <strong>week</strong> and <strong>year</strong>. The current week is filled in for you.',
        'Tap <strong>"+ Add work"</strong> on a day. On a computer the whole week is shown as a table.',
        'Enter the <strong>hours</strong>, the <strong>m²</strong> (optional) and the <strong>work area</strong>, and choose a <strong>work code</strong>. The week totals at the top update as you type.',
        'For a second work code on the same day, tap <strong>"+ Add row"</strong>. Remove a row with the trash icon.',
        'Tap <strong>"Save"</strong>. The buttons next to it download the PDF or send the report.',
      ],
    },
    {
      number: 6,
      title: "Download a PDF Report",
      subtitle: "Generate a professional report ready to send to your employer",
      imgLabel: "Report view with Download PDF button",
      instructions: [
        "Open a saved or sent report from the project page.",
        'Tap <strong>"Download PDF"</strong>.',
        "A Finnish-language PDF is generated automatically and downloaded to your device.",
        "The PDF includes your name, project details, all work entries grouped by day, and weekly totals.",
      ],
    },
    {
      number: 7,
      title: "Manage Work Codes",
      subtitle: "Customise the work codes used in your reports",
      imgLabel: "Work Codes list screen",
      instructions: [
        'Tap <strong>"Work Codes"</strong> in the navigation bar.',
        "Your account starts with four ready-made codes (1–4). All codes are yours: edit or delete any of them.",
        'Type a description and tap <strong>"Add code"</strong>. The new code gets the next free number automatically.',
        'Tap <strong>"Edit"</strong> to change a description, or the trash icon to delete a code.',
        "Your codes appear in the work entry form when creating reports.",
      ],
    },
    {
      number: 8,
      title: "View Statistics",
      subtitle: "See your overall totals across all projects",
      imgLabel: "Statistics page with totals",
      instructions: [
        'Tap <strong>"Statistics"</strong> in the navigation bar.',
        "The summary shows <strong>total hours</strong>, <strong>total area (m²)</strong>, and <strong>total earnings (€)</strong> across all saved and sent reports.",
        "Earnings are shown only if you have set hourly or area rates on your projects.",
      ],
    },
  ],

  fi: [
    {
      number: 1,
      title: "Asenna sovellus",
      subtitle: "Lisää DoneGo aloitusnäytöllesi parasta käyttökokemusta varten",
      imgLabel: "Etusivu — Asenna sovellus -painike",
      instructions: [
        'Avaa <strong><a href="https://donego.app" target="_blank">donego.app</a></strong> Chrome-selaimessa (Android) tai Safarissa (iOS).',
        'Napauta etusivun <strong>"Asenna sovellus"</strong> -painiketta.',
        '<strong>Android / Chrome:</strong> Näytölle ilmestyy asennusdialogi — napauta <em>"Asenna"</em>.',
        '<strong>iPhone / Safari:</strong> Napauta <em>Jaa</em>-kuvaketta (neliö nuolella) → <em>"Lisää Koti-näyttöön"</em> → <em>"Lisää"</em>.',
        "DoneGo-kuvake ilmestyy aloitusnäytölle. Avaa se käynnistääksesi sovelluksen koko näytöllä.",
      ],
    },
    {
      number: 2,
      title: "Luo tili",
      subtitle: "Rekisteröidy aloittaaksesi työn seurannan",
      imgLabel: "Rekisteröitymislomake",
      instructions: [
        'Napauta etusivulla <strong>"Luo tili"</strong> tai siirry osoitteeseen <code>/register</code>.',
        "Valitse <strong>roolisi</strong>: työntekijä, toiminimi, kevytyrittäjä, freelancer tai yritys. Voit vaihtaa sen myöhemmin profiilista.",
        "Syötä <strong>etunimesi</strong> ja <strong>sukunimesi</strong>.",
        "Syötä <strong>sähköpostiosoitteesi</strong> — se toimii kirjautumistunnuksenasi.",
        "Lisää halutessasi <strong>puhelinnumerosi</strong>.",
        "Luo <strong>salasana</strong> (vähintään 6 merkkiä).",
        'Napauta <strong>"Luo tili"</strong>. Sinut kirjataan sisään ja sinut ohjataan kojelaudalle.',
      ],
    },
    {
      number: 3,
      title: "Kirjaudu sisään",
      subtitle: "Kirjaudu olemassa olevaan tiliisi",
      imgLabel: "Kirjautumislomake",
      instructions: [
        'Avaa sovellus ja napauta etusivun <strong>"Kirjaudu sisään"</strong> tai siirry osoitteeseen <code>/login</code>.',
        "Syötä <strong>sähköpostiosoitteesi</strong> ja <strong>salasanasi</strong>.",
        'Valitse <strong>"Muista minut"</strong> pysyäksesi kirjautuneena tällä laitteella.',
        'Napauta <strong>"Kirjaudu sisään"</strong>.',
      ],
    },
    {
      number: 4,
      title: "Luo projekti",
      subtitle: "Projektit organisoivat raporttisi ja seuraavat ansioitasi",
      imgLabel: "Uusi projekti -lomake",
      instructions: [
        'Napauta kojelaudalla <strong>"Uusi projekti"</strong> ylänavigoinnissa tai "+" -korttia.',
        "Syötä <strong>projektin nimi</strong> (pakollinen).",
        "Lisää halutessasi <strong>projektitunnus</strong> (esim. PRJ-001) ja <strong>asiakkaan nimi</strong>.",
        "Aseta <strong>tuntihinta (€/h)</strong> arvioidaksesi ansiot kirjatuista tunneista.",
        "Aseta <strong>neliöhinta (€/m²)</strong> arvioidaksesi ansiot valmistetuista neliöistä.",
        'Napauta <strong>"Tallenna"</strong>. Projekti ilmestyy kojelaudallesi.',
      ],
    },
    {
      number: 5,
      title: "Luo viikkoraportti",
      subtitle: "Kirjaa viikoittaiset tunnit ja neliöt työkoodeittain",
      imgLabel: "Raportin täyttölomake työmerkintöjen kanssa",
      instructions: [
        "Avaa projekti kojelaudalta.",
        'Napauta <strong>"Uusi raportti"</strong>.',
        'Tarkista <strong>viikko</strong> ja <strong>vuosi</strong>. Kuluva viikko on valmiiksi täytetty.',
        'Napauta päivän kohdalla <strong>"+ Lisää työ"</strong>. Tietokoneella koko viikko näkyy taulukkona.',
        'Syötä <strong>tunnit</strong>, <strong>m²</strong> (valinnainen) ja <strong>työalue</strong>, ja valitse <strong>työkoodi</strong>. Viikon summat päivittyvät ylhäällä.',
        'Lisää samalle päivälle toinen työkoodi napauttamalla <strong>"+ Lisää rivi"</strong>. Poista rivi roskakorikuvakkeella.',
        'Napauta <strong>"Tallenna"</strong>. Viereisillä painikkeilla voit ladata PDF:n tai lähettää raportin.',
      ],
    },
    {
      number: 6,
      title: "Lataa PDF-raportti",
      subtitle: "Luo ammattimainen raportti työnantajalle lähetettäväksi",
      imgLabel: "Raportin näkymä PDF-latauspainikkeella",
      instructions: [
        "Avaa tallennettu tai lähetetty raportti.",
        'Napauta <strong>"Lataa PDF"</strong>.',
        "Suomenkielinen PDF luodaan automaattisesti ja ladataan laitteellesi.",
        "PDF sisältää nimesi, projektin tiedot, kaikki työmerkinnät päivittäin ja viikkototaalit.",
      ],
    },
    {
      number: 7,
      title: "Hallinnoi työkoodeja",
      subtitle: "Mukauta raporteissa käytettävät työkoodit",
      imgLabel: "Työkoodien listanäkymä",
      instructions: [
        'Napauta navigaatiossa <strong>"Työkoodit"</strong>.',
        "Tililläsi on valmiina neljä koodia (1–4). Kaikki koodit ovat omiasi: voit muokata tai poistaa niitä.",
        'Kirjoita kuvaus ja napauta <strong>"Lisää koodi"</strong>. Uusi koodi saa automaattisesti seuraavan vapaan numeron.',
        'Napauta <strong>"Muokkaa"</strong> muuttaaksesi kuvausta tai roskakorikuvaketta poistaaksesi koodin.',
        "Koodisi näkyvät työmerkintälomakkeessa raportteja luodessa.",
      ],
    },
    {
      number: 8,
      title: "Tilastot",
      subtitle: "Näe yhteistotaalit kaikista projekteistasi",
      imgLabel: "Tilastot-sivu kokonaissummilla",
      instructions: [
        'Napauta navigaatiossa <strong>"Tilastot"</strong>.',
        "Yhteenveto näyttää <strong>tunnit yhteensä</strong>, <strong>neliöt yhteensä (m²)</strong> ja <strong>ansiot yhteensä (€)</strong> kaikista tallennetuista ja lähetetyistä raporteista.",
        "Ansiot näytetään vain, jos projekteihin on asetettu tunti- tai neliöhinta.",
      ],
    },
  ],

  ru: [
    {
      number: 1,
      title: "Установка приложения",
      subtitle: "Добавьте DoneGo на главный экран для лучшего опыта",
      imgLabel: "Главная страница — кнопка «Установить приложение»",
      instructions: [
        'Откройте <strong><a href="https://donego.app" target="_blank">donego.app</a></strong> в браузере Chrome (Android) или Safari (iOS).',
        "Нажмите кнопку <strong>«Установить приложение»</strong> на главной странице.",
        "<strong>Android / Chrome:</strong> появится диалог установки — нажмите <em>«Установить»</em>.",
        "<strong>iPhone / Safari:</strong> нажмите значок <em>Поделиться</em> (прямоугольник со стрелкой) → <em>«На экран «Домой»»</em> → <em>«Добавить»</em>.",
        "Значок DoneGo появится на главном экране. Откройте его — приложение запустится в полноэкранном режиме.",
      ],
    },
    {
      number: 2,
      title: "Создание аккаунта",
      subtitle: "Зарегистрируйтесь, чтобы начать учёт работы",
      imgLabel: "Форма регистрации",
      instructions: [
        "На главной странице нажмите <strong>«Создать аккаунт»</strong> или откройте <code>/register</code> в браузере.",
        "Выберите <strong>роль</strong>: наёмный работник, ИП, лёгкий предприниматель, фрилансер или компания. Её можно изменить позже в профиле.",
        "Введите <strong>имя</strong> и <strong>фамилию</strong>.",
        "Введите <strong>электронную почту</strong> — она будет использоваться для входа.",
        "При желании укажите <strong>номер телефона</strong>.",
        "Придумайте <strong>пароль</strong> (не менее 6 символов).",
        "Нажмите <strong>«Создать аккаунт»</strong>. Вы будете автоматически авторизованы и попадёте на дашборд.",
      ],
    },
    {
      number: 3,
      title: "Вход в аккаунт",
      subtitle: "Войдите в существующий аккаунт",
      imgLabel: "Форма входа",
      instructions: [
        "Откройте приложение и нажмите <strong>«Войти»</strong> на главной странице или перейдите по адресу <code>/login</code>.",
        "Введите <strong>электронную почту</strong> и <strong>пароль</strong>.",
        "Отметьте <strong>«Запомнить меня»</strong>, чтобы оставаться в системе на этом устройстве.",
        "Нажмите <strong>«Войти»</strong>.",
      ],
    },
    {
      number: 4,
      title: "Создание проекта",
      subtitle: "Проекты организуют ваши отчёты и отслеживают заработок",
      imgLabel: "Форма нового проекта",
      instructions: [
        "На дашборде нажмите <strong>«Новый проект»</strong> в верхнем меню или карточку «+».",
        "Введите <strong>название проекта</strong> (обязательно).",
        "При желании добавьте <strong>код проекта</strong> (напр. PRJ-001) и <strong>имя клиента</strong>.",
        "Укажите <strong>почасовую ставку (€/ч)</strong>, чтобы оценивать заработок по часам.",
        "Укажите <strong>ставку за м² (€/м²)</strong>, чтобы оценивать заработок по площади.",
        "Нажмите <strong>«Сохранить»</strong>. Проект появится на дашборде.",
      ],
    },
    {
      number: 5,
      title: "Создание еженедельного отчёта",
      subtitle: "Записывайте часы и площадь по кодам работ за каждую неделю",
      imgLabel: "Форма заполнения отчёта с записями",
      instructions: [
        "Откройте проект с дашборда.",
        "Нажмите <strong>«Новый отчёт»</strong>.",
        'Проверьте <strong>неделю</strong> и <strong>год</strong>. Текущая неделя уже заполнена.',
        'Нажмите <strong>«+ Добавить»</strong> у нужного дня. На компьютере вся неделя показана таблицей.',
        'Введите <strong>часы</strong>, <strong>м²</strong> (по желанию) и <strong>площадь/участок</strong>, затем выберите <strong>код работы</strong>. Итоги недели вверху обновляются сразу.',
        'Чтобы добавить второй код работы в тот же день, нажмите <strong>«+ Добавить строку»</strong>. Строку можно удалить значком корзины.',
        'Нажмите <strong>«Сохранить»</strong>. Кнопки рядом скачивают PDF или отправляют отчёт.',
      ],
    },
    {
      number: 6,
      title: "Скачивание PDF-отчёта",
      subtitle: "Создайте профессиональный отчёт для работодателя",
      imgLabel: "Просмотр отчёта с кнопкой «Скачать PDF»",
      instructions: [
        "Откройте сохранённый или отправленный отчёт.",
        "Нажмите <strong>«Скачать PDF»</strong>.",
        "PDF на финском языке создаётся автоматически и скачивается на ваше устройство.",
        "PDF содержит ваше имя, данные проекта, все записи по дням и итоги за неделю.",
      ],
    },
    {
      number: 7,
      title: "Управление кодами работ",
      subtitle: "Настройте коды работ, используемые в отчётах",
      imgLabel: "Список кодов работ",
      instructions: [
        "Нажмите <strong>«Коды работ»</strong> в навигации.",
        "В аккаунте сразу есть четыре готовых кода (1–4). Все коды ваши: их можно редактировать и удалять.",
        "Введите описание и нажмите <strong>«Добавить код»</strong>. Новый код автоматически получит следующий свободный номер.",
        "Нажмите <strong>«Изменить»</strong>, чтобы поменять описание, или значок корзины, чтобы удалить код.",
        "Ваши коды будут доступны при добавлении записей в отчёт.",
      ],
    },
    {
      number: 8,
      title: "Статистика",
      subtitle: "Просматривайте общие итоги по всем проектам",
      imgLabel: "Страница статистики с общими суммами",
      instructions: [
        "Нажмите <strong>«Статистика»</strong> в навигации.",
        "Сводка показывает <strong>часы итого</strong>, <strong>площадь итого (м²)</strong> и <strong>заработок итого (€)</strong> по всем сохранённым и отправленным отчётам.",
        "Заработок отображается только если для проектов установлены почасовая или площадная ставки.",
      ],
    },
  ],
};
</script>
