<div align="center">
  <img src="./assets/hero-banner.svg" alt="Moatasem Nagy — Mobile Software Engineer" width="100%" />
</div>

<p align="center">
  <a href="https://www.linkedin.com/in/eng-moatasem-nagy/"><img src="https://img.shields.io/badge/LinkedIn-eng--moatasem--nagy-0A66C2?style=flat-square&logo=linkedin&logoColor=white" alt="LinkedIn" /></a>
  <a href="mailto:moatasemnagy3@gmail.com"><img src="https://img.shields.io/badge/Email-moatasemnagy3%40gmail.com-161B22?style=flat-square&logo=gmail&logoColor=EA4335" alt="Email" /></a>
  &nbsp;&nbsp;
  <img src="./assets/logos/west-story.png" width="20" height="20" alt="West Story" />
  <a href="https://apps.apple.com/app/west-story/id6835717040"><img src="https://img.shields.io/badge/West%20Story-App%20Store-0D96F6?style=flat-square&logo=apple&logoColor=white" alt="West Story on App Store" /></a>
  <a href="https://play.google.com/store/apps/details?id=com.weststory.app"><img src="https://img.shields.io/badge/West%20Story-Google%20Play-01875F?style=flat-square&logo=google-play&logoColor=white" alt="West Story on Google Play" /></a>
  &nbsp;&nbsp;
  <img src="./assets/logos/aljar-customer.png" width="20" height="20" alt="Aljar L-Aljar" />
  <a href="https://apps.apple.com/app/aljar-l-aljar/id6761579224"><img src="https://img.shields.io/badge/Aljar%20L--Aljar-App%20Store-0D96F6?style=flat-square&logo=apple&logoColor=white" alt="Aljar L-Aljar on App Store" /></a>
  <a href="https://play.google.com/store/apps/details?id=com.saudidelivery.aljarleljar"><img src="https://img.shields.io/badge/Aljar%20L--Aljar-Google%20Play-01875F?style=flat-square&logo=google-play&logoColor=white" alt="Aljar L-Aljar on Google Play" /></a>
</p>

<!-- LIVE_STATS_START -->
<p align="center">
  <sub>⚡ <strong>Live Sync (2026-12-27):</strong> <strong>2,510+</strong> Yearly Contributions · <strong>99+ PRs</strong> (97 Merged · 2% Share) · <strong>8</strong> Public Repos · <img src="./assets/logos/west-story.png" width="20" height="20" alt="West Story" /> <strong>West Story</strong> <code>v1.0.2</code> · <img src="./assets/logos/aljar-customer.png" width="20" height="20" alt="Aljar L-Aljar" /> <strong>Aljar L-Aljar</strong> <code>v1.9.22</code> · <strong>2+ Years</strong> Experience</sub>
</p>
<!-- LIVE_STATS_END -->

<br />

**Freelance Mobile Engineer · Saudi Arabia & Egypt** with **2+ years of experience** shipping production cross-platform applications (**iOS & Android**), backed by **2,485+ contributions** and **99+ PRs** over the past year. Location: **Egypt · Open to On-Site, Hybrid & Remote**. I hold a 2026 **B.Sc. in Electronics & Communications Engineering** from the **Faculty of Engineering, Mansoura University** (**Very Good, 83.16%**), graduated from the **ITI Mobile Applications (Flutter)** track, and earned **10x Cisco Networking Academy** certifications. My work centers on Feature-First Clean Architecture, predictable state management (**BLoC / Cubit**), real-time client-server systems, Saudi & MENA payment integrations, and zero-downtime **Shorebird OTA** delivery.

<br />

<div align="center">
  <img src="./assets/shipped-impact.svg" alt="Engineering Highlights" width="100%" />
</div>

<br />

## Shipped Production Apps & Engineering Case Studies

Commercial client repositories remain private under NDA; each public showcase below documents the live architecture and app screens alongside verified App Store and Google Play releases, while **Flutter Clean BLoC Blueprint** provides runnable, CI-tested open-source code.

| Project | Status & Scope | Architecture & Engineering Highlights | Links |
| :--- | :--- | :--- | :--- |
| <img src="./assets/logos/west-story.png" width="20" height="20" alt="West Story" /> **West Story** | **Live Production** · Saudi E-Commerce | Bilingual **AR/EN** (RTL/LTR) Shopify Flutter app using **GraphQL + REST** sync, **Moyasar / Apple Pay / STC Pay / Tabby / Tamara** checkout, **Socket.IO** updates, **Shorebird OTA**, and **Sentry** telemetry. | [Showcase & Screens](https://github.com/Moatasem-Official/west-story-showcase) · [App Store](https://apps.apple.com/app/west-story/id6835717040) · [Google Play](https://play.google.com/store/apps/details?id=com.weststory.app) |
| <img src="./assets/logos/aljar-customer.png" width="20" height="20" alt="Aljar L-Aljar" /> **Aljar L-Aljar** | **Live & Ongoing** · Saudi Food Delivery | Multi-app Flutter ecosystem (**Customer + Admin / Restaurant / Driver**) with live **Google Maps** tracking, **WebSockets**, **Paymob** payments, in-app **Wallet / Loyalty**, and **Shorebird OTA**. | [Showcase & Screens](https://github.com/Moatasem-Official/aljar-delivery-showcase) · [App Store](https://apps.apple.com/app/aljar-l-aljar/id6761579224) · [Google Play](https://play.google.com/store/apps/details?id=com.saudidelivery.aljarleljar) |
| <img src="./assets/logos/edueye.png" width="20" height="20" alt="EduEye" /> **EduEye** | **2026 B.Sc. Graduation Project** · Smart School IoT | **30+ module** multi-role Flutter ecosystem (Parent, Teacher, Admin) featuring **NFC** gate & absence **FCM** alerts, an **AI voice assistant**, **Stripe** tuition payments, and **Biometric** auth. | [Showcase & Screens](https://github.com/Moatasem-Official/edueye-smart-school) |
| **Flutter Clean BLoC Blueprint** | **Open-Source** · Architecture Template | Production-ready Feature-First **Clean Architecture** starter with **BLoC**, **GetIt** DI, typed **Dio** networking, **Unit & BLoC tests**, and **GitHub Actions** CI. | [Source Code & CI](https://github.com/Moatasem-Official/flutter-clean-bloc-blueprint) |

<br />

## How I Engineer Mobile Apps

<div align="center">
  <img src="./assets/architecture-flow.svg" alt="Production Mobile Architecture Flow" width="100%" />
</div>

- **Strict Feature-First Boundaries:** Features own their `presentation`, `domain`, and `data` layers independently. Business rules live in pure Dart use cases with explicit `Either<Failure, T>` error contracts rather than leaking SDK or HTTP details into the UI.
- **Deterministic State & Real-Time Resilience:** BLoC and Cubit transitions are kept explicit and testable, while WebSocket / Socket.IO streams and Dio interceptors handle token refresh, reconnects, and RTL/LTR localization without dropping active user flows.
- **Observable Releases Without Store Bottlenecks:** Production builds ship with structured **Sentry** crash/breadcrumb context and **Shorebird OTA** code push, enabling hotfixes to reach iOS and Android users immediately alongside CI-verified store releases.

<br />

## Core Technical Stack

| Layer | Technologies |
| :--- | :--- |
| **Mobile & Core** | ![Flutter](https://img.shields.io/badge/Flutter-02569B?style=flat-square&logo=flutter&logoColor=white) ![Dart](https://img.shields.io/badge/Dart-0175C2?style=flat-square&logo=dart&logoColor=white) ![iOS](https://img.shields.io/badge/iOS-161B22?style=flat-square&logo=apple&logoColor=white) ![Android](https://img.shields.io/badge/Android-3DDC84?style=flat-square&logo=android&logoColor=161B22) ![C++](https://img.shields.io/badge/C++-00599C?style=flat-square&logo=cplusplus&logoColor=white) |
| **Architecture & State** | ![Clean Architecture](https://img.shields.io/badge/Clean_Architecture-14B8A6?style=flat-square) ![BLoC / Cubit](https://img.shields.io/badge/BLoC_%2F_Cubit-38BDF8?style=flat-square) ![GetIt](https://img.shields.io/badge/GetIt_DI-161B22?style=flat-square) ![Dartz / Either](https://img.shields.io/badge/Either_Error_Handling-161B22?style=flat-square) |
| **Networking & Real-Time** | ![Dio](https://img.shields.io/badge/Dio_REST-161B22?style=flat-square) ![GraphQL](https://img.shields.io/badge/GraphQL-E10098?style=flat-square&logo=graphql&logoColor=white) ![Socket.IO](https://img.shields.io/badge/Socket.IO-161B22?style=flat-square&logo=socketdotio&logoColor=white) ![WebSockets](https://img.shields.io/badge/WebSockets-38BDF8?style=flat-square) ![Hive](https://img.shields.io/badge/Hive_%2F_Local_Cache-161B22?style=flat-square) |
| **Payments & Location** | ![Apple Pay](https://img.shields.io/badge/Apple_Pay-161B22?style=flat-square&logo=applepay&logoColor=white) ![Stripe](https://img.shields.io/badge/Stripe-635BFF?style=flat-square&logo=stripe&logoColor=white) ![Moyasar](https://img.shields.io/badge/Moyasar-14B8A6?style=flat-square) ![Tabby & Tamara](https://img.shields.io/badge/Tabby_%26_Tamara-161B22?style=flat-square) ![Paymob](https://img.shields.io/badge/Paymob-0A66C2?style=flat-square) ![Google Maps](https://img.shields.io/badge/Google_Maps_SDK-4285F4?style=flat-square&logo=googlemaps&logoColor=white) |
| **Firebase, Release & CI/CD** | ![Firebase](https://img.shields.io/badge/Firebase_Auth_%26_FCM-FFCA28?style=flat-square&logo=firebase&logoColor=161B22) ![Shorebird](https://img.shields.io/badge/Shorebird_OTA-38BDF8?style=flat-square) ![Sentry](https://img.shields.io/badge/Sentry-362D59?style=flat-square&logo=sentry&logoColor=white) ![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2088FF?style=flat-square&logo=githubactions&logoColor=white) ![App Store & Play Console](https://img.shields.io/badge/App_Store_%26_Play_Console-161B22?style=flat-square) |

<br />

## Contribution Activity

<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Moatasem-Official/Moatasem-Official/output/github-contribution-grid-snake-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/Moatasem-Official/Moatasem-Official/output/github-contribution-grid-snake.svg" />
    <img alt="GitHub contribution grid snake animation" src="https://raw.githubusercontent.com/Moatasem-Official/Moatasem-Official/output/github-contribution-grid-snake.svg" width="100%" />
  </picture>
</div>

<br />

<p align="center">
  <sub>Freelance Mobile Engineer · Saudi Arabia &amp; Egypt · Location: Egypt · Open to On-Site, Hybrid &amp; Remote · <a href="mailto:moatasemnagy3@gmail.com">moatasemnagy3@gmail.com</a> · <a href="https://www.linkedin.com/in/eng-moatasem-nagy/">LinkedIn</a></sub>
</p>
