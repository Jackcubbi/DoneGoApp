<template>
  <div class="gdpr-page">
    <!--

    <LangFab />

    -->

    <div class="gdpr-card">
      <h1 class="gdpr-card__title">Privacy Policy</h1>
      <p class="gdpr-card__updated">Last updated: April 4, 2026</p>

      <section class="gdpr-section">
        <h2>1. Who We Are</h2>
        <p>
          DoneGo is a work tracking and reporting application developed by
          <strong>Rostsin Dev</strong>. This policy explains how we collect,
          store, and use your personal data when you use the DoneGo application
          at <a href="https://donego.rostsin.com">donego.rostsin.com</a>.
        </p>
      </section>

      <section class="gdpr-section">
        <h2>2. Data We Collect</h2>
        <ul>
          <li>
            <strong>Account data:</strong> your first name, last name, email
            address, and optional phone number provided at registration.
          </li>
          <li>
            <strong>Work data:</strong> projects, work entries (hours, area,
            work codes), and weekly reports you create inside the app.
          </li>
          <li>
            <strong>Technical data:</strong> standard server logs (IP address,
            browser type, timestamps) retained for up to 30 days for security
            purposes.
          </li>
        </ul>
      </section>

      <section class="gdpr-section">
        <h2>3. How We Use Your Data</h2>
        <ul>
          <li>To provide and operate the DoneGo service.</li>
          <li>To generate PDF weekly reports from your work entries.</li>
          <li>To authenticate your identity and keep your account secure.</li>
          <li>We do <strong>not</strong> sell your data to third parties.</li>
          <li>We do <strong>not</strong> use your data for advertising.</li>
        </ul>
      </section>

      <section class="gdpr-section">
        <h2>4. Data Storage & Security</h2>
        <p>
          Your data is stored on servers within the European Union. We use
          industry-standard encryption (HTTPS/TLS) for all data in transit.
          Passwords are stored as salted cryptographic hashes and are never
          readable by staff.
        </p>
      </section>

      <section class="gdpr-section">
        <h2>5. Your Rights (GDPR)</h2>
        <p>
          Under the EU General Data Protection Regulation (GDPR) you have the
          right to:
        </p>
        <ul>
          <li><strong>Access</strong> the personal data we hold about you.</li>
          <li><strong>Correct</strong> inaccurate data.</li>
          <li><strong>Delete</strong> your account and all associated data.</li>
          <li><strong>Export</strong> your data in a portable format.</li>
          <li>
            <strong>Object</strong> to or restrict processing of your data.
          </li>
        </ul>
        <p>
          To exercise any of these rights, contact us at
          <a href="mailto:support@rostsin.com.">support@rostsin.com.</a>. We
          will respond within 30 days.
        </p>
      </section>

      <section class="gdpr-section">
        <h2>6. Cookies</h2>
        <p>
          DoneGo does not use third-party tracking cookies. We store a session
          token in your browser's <code>localStorage</code> solely to keep you
          logged in. This is strictly necessary for the app to function.
        </p>
      </section>

      <section class="gdpr-section">
        <h2>7. Data Retention</h2>
        <p>
          We retain your account and work data for as long as your account is
          active. If you request deletion, all personal data is permanently
          removed within 14 days.
        </p>
      </section>

      <section class="gdpr-section">
        <h2>8. Changes to This Policy</h2>
        <p>
          We may update this policy occasionally. Material changes will be
          communicated via the application. Continued use after notification
          constitutes acceptance.
        </p>
      </section>

      <section class="gdpr-section">
        <h2>9. Contact</h2>
        <p>
          Questions or complaints? Contact us at
          <a href="mailto:support@rostsin.com.">support@rostsin.com.</a>.
        </p>
      </section>

      <div class="gdpr-footer">
        <RouterLink to="/" class="btn btn--outline"
          ><ArrowLeftIcon :size="18" /> Back to Home</RouterLink
        >
        <RouterLink to="/register" class="btn btn--primary"
          >Create Account</RouterLink
        >
      </div>
    </div>
  </div>
</template>

<script setup>
import { ArrowLeftIcon } from "lucide-vue-next";
import LangFab from "../components/LangFab.vue";
</script>
