
# ISP Management Platform – PRD
 · 
## ১. Overview
এই PRD একটি ISP-র জন্য ক্লায়েন্ট ম্যানেজমেন্ট, বিলিং, CRM, ডিভাইস ইন্টিগ্রেশন ও কানেকশন মনিটরিং একত্রে করার Django + React + PostgreSQL ওয়েব অ্যাপ এবং মোবাইল অ্যাপের স্কোপ ঠিক করে।
সমস্যা: ক্লায়েন্ট ডেটা, বিল, রাউটার/OLT স্ট্যাটাস ও সাপোর্ট টিকেট আলাদা আলাদা টুলে থাকলে বিল বকেয়া ধরা পড়ে দেরিতে, ডাউন কাস্টমার চেনা যায় না, সাপোর্ট ধীর হয়।
লক্ষ্য:

একটি সিস্টেমে কাস্টমার লাইফসাইকেল (অনবোর্ডিং → বিলিং → সাপোর্ট → ডিসকানেক্ট) পরিচালনা

MikroTik, FreeRADIUS, OLT/ONU ও SNMP মনিটরিংয়ের সাথে রিয়েল-টাইম সংযোগ

অটোমেটেড মাসিক বিল, পেমেন্ট গেটওয়ে (bKash/Nagad/ব্যাংক) ও অটো-সাসপেন্ড/রিস্টোর

১০ হাজার থেকে ১ লক্ষ সাবস্ক্রাইবার পর্যন্ত স্কেলযোগ্য আর্কিটেকচার
সফলতার মাপকাঠি (প্রস্তাবিত, নিশ্চিত করুন):

মেট্রিক | 
টার্গেট | 

মাসিক বিল জেনারেশন | 
১ লক্ষ ইনভয়েস ৩০ মিনিটের কম | 

পেমেন্ট থেকে সার্ভিস রিস্টোর | 
৬০ সেকেন্ডের কম | 

ডিভাইস ডাউন অ্যালার্ট | 
২ মিনিটের মধ্যে | 

API p95 latency | 
৩০০ ms এর কম | 

বকেয়া আদায়ের হার | 
বর্তমানের চেয়ে ১৫% বেশি | 
## ২. ভিডিও থেকে প্রাপ্ত ইনসাইট
ভিডিও দুটি ISP নিয়ে নয়: একটি scalable system design (Lunch Roulette উদাহরণ), অন্যটি Django REST + React + PostgreSQL প্রজেক্ট সেটআপ। তাই এখান থেকে শুধু আর্কিটেকচার ও টেক-স্ট্যাক সিদ্ধান্ত নেওয়া হয়েছে; ISP ডোমেইন ফিচার আপনার প্রজেক্ট কনটেক্সট ও ইন্ডাস্ট্রি স্ট্যান্ডার্ড থেকে এসেছে।

ভিডিও ধারণা | 
ISP সিস্টেমে প্রয়োগ | 

Stateless সার্ভার + load balancer + health check | 
একাধিক Django API ইনস্ট্যান্স; সেশন/JWT shared store (Redis)-এ | 

Index (B-tree) দিয়ে full table scan এড়ানো | 
username, MAC, customer_id, invoice_month-এ ইনডেক্স | 

Cache-aside + TTL + invalidation (Redis) | 
ড্যাশবোর্ড কাউন্টার, ডিভাইস স্ট্যাটাস, প্যাকেজ লিস্ট | 

Read replica + failover | 
রিপোর্ট কোয়েরি replica-তে; primary ফেল করলে promote | 

Sharding / hot-key সতর্কতা | 
শুরুতে দরকার নেই; ১ লক্ষ+ ক্লায়েন্টে ট্রানজেকশন টেবিল partition | 

Object storage + CDN | 
NID কপি, ইনভয়েস PDF, টিকেট ছবি S3-সামঞ্জস্যপূর্ণ স্টোরে | 

Message queue + workers + dead-letter queue | 
বাল্ক SMS/ইনভয়েস জেনারেশন, SNMP পোলিং, রাউটার কমান্ড (Celery + Redis/RabbitMQ) | 

Idempotency key + unique constraint | 
পেমেন্ট ওয়েবহুক/রিট্রাই-এ দ্বৈত চার্জ রোধ; ইনভয়েস (client, month) unique | 

Rate limiting (token bucket, 429) | 
লগইন, পেমেন্ট ওয়েবহুক, পাবলিক API | 

Timeout, exponential backoff + jitter, circuit breaker | 
MikroTik/OLT/SMS গেটওয়ে কল; ডিভাইস অফলাইন হলে graceful degradation | 

Golden signals (latency, traffic, errors, saturation) + P99 | 
Prometheus/Grafana ড্যাশবোর্ড; অ্যাপ নিজের মনিটরিং | 

Django REST + React (Vite) + PostgreSQL, .env কনফিগ, CORS শুধু ফ্রন্টএন্ড অরিজিনের জন্য | 
স্ট্যান্ডার্ড মনোরিপো: backend/, frontend/, mobile/; secrets কোডে নয় | 
মূল নীতি (ভিডিও ১): সরল শুরু করুন, প্রতিটি নতুন কম্পোনেন্ট যোগ করুন শুধু যখন বলতে পারবেন সে কোন সমস্যা সমাধান করে।
## ৩. ইউজার রোল ও পারসোনা
ছয়টি রোল; প্রতিটির অ্যাক্সেস RBAC দিয়ে নিয়ন্ত্রিত।

রোল | 
প্রধান কাজ | 
প্ল্যাটফর্ম | 

Super Admin / মালিক | 
সব সেটিং, রিপোর্ট, ইউজার ম্যানেজমেন্ট | 
ওয়েব | 

Billing/Accounts | 
ইনভয়েস, পেমেন্ট, রিফান্ড, ডিসকাউন্ট | 
ওয়েব | 

NOC/নেটওয়ার্ক ইঞ্জিনিয়ার | 
ডিভাইস, মনিটরিং, অ্যালার্ট, প্যাকেজ-প্রোফাইল | 
ওয়েব + মোবাইল | 

সাপোর্ট এজেন্ট | 
টিকেট, কল লগ, ক্লায়েন্ট ভেরিফিকেশন | 
ওয়েব + মোবাইল | 

ফিল্ড টেকনিশিয়ান | 
ইনস্টলেশন, ONU রেজিস্ট্রেশন, ফল্ট ঠিক | 
মোবাইল | 

রিসেলার/সাব-এজেন্ট | 
নিজের ক্লায়েন্ট ও ওয়ালেট | 
ওয়েব + মোবাইল | 

গ্রাহক | 
বিল দেখা/পরিশোধ, টিকেট, ইউসেজ | 
মোবাইল + পোর্টাল | 
## ৪. কার্যকরী মডিউল (Functional Requirements)
প্রতিটি রিকোয়ারমেন্টে অগ্রাধিকার: P0 = MVP, P1 = পরের রিলিজ, P2 = ভবিষ্যৎ।
### ৪.১ ক্লায়েন্ট ম্যানেজমেন্ট

P0: ক্লায়েন্ট প্রোফাইল (নাম, ফোন, NID, ঠিকানা, জিও-লোকেশন, অ্যাসেট/ডকুমেন্ট আপলোড), অনন্য customer_id

P0: কানেকশন টাইপ: PPPoE / Hotspot / Static IP / Fiber (ONU); PPPoE username, পাসওয়ার্ড (এনক্রিপ্টেড), MAC/ONU serial বাইন্ডিং

P0: স্ট্যাটাস ইউজার: Pending → Active → Suspended → Disconnected → Terminated

P0: প্যাকেজ/স্পিড প্ল্যান, প্ল্যান আপগ্রেড/ডাউনগ্রেড (প্রো-রেটা বিলিং)

P0: বাল্ক ইমপোর্ট/এক্সপোর্ট (CSV/Excel), সার্চ/ফিল্টার

P1: রিসেলার/সাব-এজেন্ট হাইয়ারার্কি, স্থানান্তর (লোকেশন চেন্জ)

P1: মাল্টি-ব্রাঞ্চ/জোন ও POP ম্যানেজমেন্ট
### ৪.২ বিলিং ও পেমেন্ট

P0: অটো মাসিক/প্রিপেইড/পোস্টপেইড ইনভয়েস; বিলিং সাইকেল (১ তারিখ বা অ্যাক্টিভেশন তারিখের ভিত্তিতে), ইনভয়েস (client, মাস) unique constraint

P0: পেমেন্ট মেথড: ক্যাশ, bKash, Nagad, ব্যাংক ট্রান্সফার, ওয়ালেট/আগাম জমা; ওয়েবহুক idempotency key দিয়ে সুরক্ষিত

P0: ডিউ ডেট অতিক্রম করলে অটো-সাসপেন্ড (RADIUS/MikroTik-এ পুশ) ও পেমেন্টে অটো-রিস্টোর

P0: রিসিপ্ট/ইনভয়েস PDF, SMS/WhatsApp/ইমেইল নোটিফিকেশন

P1: ডিসকাউন্ট/মাফ, লেট ফি, রিফান্ড/ক্রেডিট নোট, VAT ও রিসেলার কমিশন

P1: অ্যাকাউন্টিং: খরচ, লেজার, দৈনিক ক্যাশ ক্লোজিং, রিপোর্ট (আয়, বকেয়া, মিনি-P&L)

নিয়ম: আর্থিক রেকর্ড immutable (সংশোধন = নতুন adjustment এন্ট্রি), সব পরিবর্তনে audit log
### ৪.৩ CRM ও সাপোর্ট

P0: লিড → কনভার্সন পাইপলাইন (নতুন সংযোগ অনুরোধ, সার্ভে স্ট্যাটাস, অনবোর্ডিং ওয়ার্ক অর্ডার)

P0: টিকেট সিস্টেম: অগ্রাধিকার, SLA টাইমার, এসকেলেশন, এজেন্ট অ্যাসাইনমেন্ট, নোট/অ্যাটাচমেন্ট

P0: টিকেট থেকে ডিভাইস ও কানেকশন স্ট্যাটাস দেখা (এক স্ক্রিনে সব তথ্য)

P1: ক্লায়েন্ট টাইমলাইন (বিল, পেমেন্ট, টিকেট, কল, SMS), কল লগ, ফলো-আপ রিমাইন্ডার

P1: ফিল্ড সার্ভিস অর্ডার ও টেকনিশিয়ান শিডিউলিং

P1: ক্যাম্পেইন/বাল্ক SMS, কস্টমার সাতিসফ্যাকশন (CSAT/NPS), চার্ণ রিস্ক স্কোর

P2: নলেজ বেস, যোগায়োগের AI সাহায্য (টিকেট সারাংশ)
## ৫. ডিভাইস ইন্টিগ্রেশন ও কানেকশন মনিটরিং
ডিভাইস সরাসরি API-এর সামনে নয়, একটি আলাদা Device Gateway সার্ভিস (Celery worker) দিয়ে যায়, যাতে timeout, retry (exponential backoff + jitter) ও circuit breaker থাকে; একটি রাউটার সাড়া দিলে বাকিগুলো আটকাবে না।
### ৫.১ ইন্টিগ্রেশন স্থান

ডিভাইস/সিস্টেম | 
প্রোটোকল | 
কাজ | 
অগ্রাধিকার | 

MikroTik RouterOS | 
RouterOS API (TLS) | 
PPP secret সিঙ্ক, প্রোফাইল/স্পিড, অনলাইন সেশন, disable/enable, queue | 
P0 | 

FreeRADIUS | 
SQL (PostgreSQL) + CoA/Disconnect | 
Auth/Accounting, ব্যান্ডউইথ প্ল্যান, সাসপেন্ড/রিজিউম রিয়েল-টাইম | 
P0 | 

V-SOL EPON OLT (V1600D4-L ৪ পোর্ট, V1600D8 ৮ পোর্ট) / ONU | 
SNMP v2c/v3 + V-SOL CLI (SSH/Telnet); ফার্মওয়্যারভেদে ওয়েব API | 
ONU রেজিস্ট্রেশন, Rx/Tx পাওয়ার, সিগন্যাল, অনলাইন/অফলাইন | 
P0 | 

Juniper MX80 / কোর রাউটার | 
SNMP, NETCONF (P1) | 
ইন্টারফেস ট্রাফিক, BGP স্ট্যাটাস, CPU/মেমোরি | 
P1 | 

Cacti / Prometheus | 
HTTP/API বা শেয়ার্ড ডেটা | 
পুরনো গ্রাফ লিংক/এমবেড | 
P1 | 

SMS গেটওয়ে / Payment Gateway | 
REST + Webhook | 
নোটিফিকেশন, পেমেন্ট কনফার্মেশন | 
P0 | 
### ৫.২ কানেকশন মনিটরিং

P0: রিয়েল-টাইম ক্লায়েন্ট স্ট্যাটাস (Online/Offline), সেশন ডিউরেশন, IP, MAC, রিয়েল স্পিড

P0: ডিভাইস হেলথ চেক (পিং/SNMP পোলিং প্রতি ৩০ সেকেন্ড কনফিগারেবল); ডাউন হলে ২ মিনিটের মধ্যে অ্যালার্ট (SMS/পুশ/ইমেইল)

P0: MAC ম্যাচিং: স্টোরড MAC নরমালাইজড আকারে তুলনা; MAC মিসম্যাচ হলে ফ্ল্যাগ (সম্ভাব্য শেয়ারিং/ক্লোন)

P0: মাসিক ইউজেজ ও ট্রাফিক গ্রাফ (RADIUS accounting থেকে), টোপ ইউজার

P1: প্রতি OLT PON পোর্টে অনলাইন ONU গণনা, মাস আউটেজ ডিটেকশন (একই PON/পোলে বহু ক্লায়েন্ট ডাউন = আউটেজ ইনসিডেন্ট)

P1: অটো টিকেট তৈরি (আউটেজ হলে প্রভাবিত ক্লায়েন্টের জন্য একটি মাস্টার টিকেট), ডাউনটাইম নিয়ে SLA রিপোর্ট

P1: নেটওয়ার্ক ম্যাপ/টোপোলজি ভিউ, জিও ম্যাপে ক্লায়েন্ট/ডিভাইস

P2: অ্যানমালি ডিটেকশন, ক্যাপাসিটি প্ল্যানিং পূর্বাভাস

P0 (প্রায় ১০০ OLT, মিশ্র ফার্মওয়্যার): প্রতিটি OLT-এ capability probe চালিয়ে SNMP বা CLI অ্যাডাপ্টার বাছাই; পোলিং Celery worker পুলে, প্রতি OLT-এ একসাথে একটি সেশন, ব্যর্থ OLT-এ circuit breaker। বেসলাইন প্রায় ১০,০০০ ক্লায়েন্ট/ONU।
### ৫.৩ নিরাপত্তা ও স্থিতিশীলতা

ডিভাইস ক্রেডেনশিয়াল এনক্রিপ্টেড (ভাউল্ট/KMS) সংরক্ষণ; কোড/লগে পাসওয়ার্ড নয়

রাউটারে শুধু অ্যাপ সার্ভারের IP থেকে অ্যাক্সেস (ফায়ারওয়াল allowlist), লেস-প্রিভিলেজ ইউজার

সব রিমোট কমান্ড অডিট লগে (কে, কোন ডিভাইসে, কখন, ফলাফল)

SNMP ব্যর্থ হলে পুরনো স্ট্যাটাস মুছে না ফেলে “Unknown” দেখানো (ভুল “Online/Offline” নয়)
## ৬. মোবাইল অ্যাপ
React Native (একটি কোডবেজ, Android + iOS) দিয়ে দুটি অ্যাপ: গ্রাহক অ্যাপ ও স্টাফ/ফিল্ড অ্যাপর। সবাই একই REST API (JWT) ব্যবহার করে।
### ৬.১ গ্রাহক অ্যাপ

P0: OTP লগইন, প্ল্যান ও মেয়াদ দেখা, বিল ও পেমেন্ট হিস্টোরি, bKash/Nagad পেমেন্ট

P0: কানেকশন স্ট্যাটাস (অনলাইন/অফলাইন), সাপোর্ট টিকেট তৈরি/ট্র্যাকিং, পুশ নোটিফিকেশন (বিল ডিউ, আউটেজ)

P1: প্ল্যান আপগ্রেড অনুরোধ, স্পিড টেস্ট, রেফার্ল, বাংলা/ইংরেজি ভাষা
### ৬.২ স্টাফ/ফিল্ড অ্যাপ

P0: প্রতিদিনের কাজ/টিকেট তালিকা, ক্লায়েন্ট সার্চ, ক্লায়েন্ট লোকেশন নেভিগেশন, কল ও WhatsApp লিংক

P0: বিল আদায় (ক্যাশ/মোবাইল পেমেন্ট, রিসিপ্ট প্রিন্ট/শেয়ার), অফলাইন মোড + সিঙ্ক

P0: ইনস্টলেশন: ONU সিরিয়াল QR স্ক্যান, ফটো আপলোড, কানেকশন টেস্ট, সিগন্যাল পাওয়ার দেখা

P1: NOC লাইভ অ্যালার্ট, রিমোট রিস্টার্ট/সাসপেন্ড (অনুমতি সাপেক্ষে)
### ৬.৩ মোবাইল-স্পেসিফিক নিয়ম

অনলাইন-ফার্স্ট (লোকাল কিউ + সিঙ্ক), দুর্বল নেটওয়ার্কে রিট্রাই

টোকেন সিকিউর স্টোরেজ (Keychain/Keystore), বায়োমেট্রিক লক (স্টাফ অ্যাপ)

পেমেন্টের জন্য idempotency key প্রতি অ্যাকশনে একবার তৈরি (রিট্রাইয়ে দ্বৈত চার্জ নয়)

স্টোর রিলিজ: Google Play + App Store; অ্যাপ ভার্সন কন্ট্রোল (force-update ফ্ল্যাগ)
## ৭. আর্কিটেকচার, ডাটা মডেল ও API
শুরুতে modular monolith (একটি Django প্রজেক্ট, আলাদা Django app), যাতে ছোট টিম দ্রুত ডেলিভার করতে পারে; ভিডিওর নীতি অনুযায়ী microservices শুধু যখন স্পষ্ট সমস্যা থাকবে (যেমন Device Gateway আলাদা স্কেল হলে)।
### ৭.১ কম্পোনেন্ট

স্তর | 
টেকনোলজি | 
কাজ | 

ফ্রন্টএন্ড | 
React (Vite) + Tailwind CSS | 
অ্যাডমিন/NOC/এজেন্ট পোর্টাল | 

মোবাইল | 
React Native | 
গ্রাহক + স্টাফ অ্যাপ | 

API | 
Django + Django REST Framework, JWT | 
বিজনেস লজিক, RBAC | 

ডাটাবেজ | 
PostgreSQL (primary + read replica) | 
লেনদেন, ক্লায়েন্ট, টিকেট | 

Cache/Session/Broker | 
Redis | 
cache-aside, rate limit, Celery broker | 

Background | 
Celery + Celery Beat | 
ইনভয়েস, SMS, ডিভাইস পোলিং, রিট্রাই + dead-letter | 

রিয়েলটাইম | 
Django Channels / WebSocket | 
লাইভ স্ট্যাটাস, অ্যালার্ট | 

প্রতিনিধি/রিভার্স প্রক্সি | 
Nginx (load balancer, TLS, rate limit) | 
একাধিক stateless API ইনস্ট্যান্স | 

ফাইল | 
S3-সামঞ্জস্যপূর্ণ (MinIO/ক্লাউড) | 
NID, ইনভয়েস PDF | 

মনিটরিং | 
Prometheus + Grafana + Sentry | 
golden signals, P99, এরর | 

ডিপ্লয় | 
Docker + VMs (Proxmox), CI/CD | 
production-এ সবসময় চালু VM | 
### ৭.২ মূল ডাটা এনটিটি (সারাংশ)

এনটিটি | 
মূল ফিল্ড / নিয়ম | 

Customer | 
customer_id (unique), নাম, ফোন, NID, ঠিকানা, status, reseller_id | 

Connection | 
customer, type, pppoe_username (unique), mac (নরমালাইজড, index), onu_serial, olt_port, plan | 

Plan | 
name, speed, price, billing_type, validity | 

Invoice | 
customer, month, amount, due_date, status; unique(customer, month) | 

Payment | 
invoice, method, amount, gateway_txn_id (unique), idempotency_key (unique) | 

LedgerEntry | 
immutable ডেবিট/ক্রেডিট এনট্রি | 

Ticket / TicketEvent | 
priority, SLA, assignee, linked device | 

Device / DeviceStatusLog | 
type, IP, credentials_ref, last_seen; সময়-পার্টিশনড লগ | 

Session (RADIUS acct) | 
username, start/stop, bytes, IP, MAC | 

AuditLog | 
user, action, entity, before/after, ip | 
এই তালিকা সংক্ষিপ্ত; টেবিলের নাম, কলাম ও constraint-এর চূড়ান্ত রূপ §১০-এ।
এটি সারাংশ। টেবিলের নাম, কলাম, ইনডেক্স ও সম্পর্কের চূড়ান্ত সংজ্ঞা §১০-এ; অমিল থাকলে §১০ প্রযোজ্য (যেমন Session = monitoring_radius_session, LedgerEntry = billing_ledger_entry)।
### ৭.৩ API নীতি

REST + OpenAPI স্কিমা, /api/v1/ ভার্সিনিং, পেজিনেশন বাধ্যতামূলক

পেমেন্ট/বিল রাইটে Idempotency-Key হেডার; ব্যাকগ্রাউন্ড জবের আইডি নির্ধারিত (রাউন্ড+সদস্য ধরণের) যাতে ডুপ্লিকেট জব স্কিপ হয়

Rate limit (token bucket): লগইন ১০/মিনিট, পেমেন্ট ১০/মিনিট/ইউজার; অতিক্রমে 429

Webhook (পেমেন্ট গেটওয়ে): স্াইনেচার ভেরিফিকেশন + রিপ্লে প্রটেকশন

ফ্রন্টএন্ড থেকে শুধু অনুমোদিত অরিজিন CORS দিয়ে অ্যাক্সেস; সিক্রেট .env/ভাউল্টে, কোডে নয়

স্কেলিং: ইনডেক্স (customer_id, mac, pppoe_username, invoice month), read replica রিপোর্টে, বড় টেবিল (লগ/সেশন) মাসিক partition
## ৮. নন-ফাংশনাল রিকোয়ারমেন্ট ও সিকিউরিটি

ক্ষেত্র | 
রিকোয়ারমেন্ট | 

পারফরম্যান্স | 
API p95 < 300 ms, P99 < 1 s; লিস্ট পেজ < 2 s; বাল্ক ইনভয়েস ১ লক্ষ < 30 মিনিট | 

স্কেল | 
১ লক্ষ ক্লায়েন্ট, ২০০ সমকালীন অ্যাডমিন, ১০,০০০ মোবাইল ইউজার | 

উপলব্ধতা | 
৩৩.০% আপটাইম (মাসে প্রায় ৭৩ মিনিট ডাউন); DB ফেইলওভার | 

ব্যাকআপ/DR | 
দৈনিক DB ব্যাকআপ + WAL; RPO ≤ ১৫ মিনিট, RTO ≤ ১ ঘন্টা; ব্যাকআপ অন-সাইট + Google Drive/অফ-সাইট; নিয়মিত restore টেস্ট | 

সিকিউরিটি | 
TLS, JWT + refresh, পাসওয়ার্ড hash (Argon2), অ্যাডমিনে 2FA, RBAC, সর্বনিম্ন প্রিভিলেজ | 

ডেটা সুরক্ষা | 
NID/ফোন ফিল্ড এনক্রিপ্ট, লগে PII মাস্ক, ফাইল প্রাইভেট বাকেট + signed URL | 

পেমেন্ট | 
কার্ড ডেটা নিজে সংরক্ষণ নয় (গেটওয়ে হোস্টেড); webhook স্াইনেচার ভেরিফাই | 

অডিট | 
সব আর্থিক/ডিভাইস কাজ লগবদ্ধ, লগ ১ বছর সংরক্ষণ | 

মনিটরিং | 
golden signals ড্যাশবোর্ড, অ্যালার্ট (এরর রেট, কিউ লেগ, ডিস্ক, replication lag) | 

স্থানীয়তা | 
বাংলা/ইংরেজি UI, BDT করার ফরম্যাট, Asia/Dhaka টাইমজোন, বাংলা SMS (Unicode) | 

টেস্টিং | 
ইউনিট + ইন্টিগ্রেশন (সিমুলেটেড রাউটার/SNMP), পেমেন্ট idempotency টেস্ট, লোড টেস্ট; কোনো সিকিউরিটি/টেস্ট বাদ নয় | 
## ৯. রোডম্যাপ, ঝুঁকি ও ওপেন প্রশ্ন
### ৯.১ রোডম্যাপ (সময়সীমা অনুমানিক, টিম সাইজ মেনে ঠিক করুন)

ফেজ ০ (২ সপ্তাহ): রিপো সাজানো (backend/, frontend/, mobile/), PostgreSQL + Redis + Docker, CI, .env ব্যবস্থাপনা

ফেজ ১ – MVP (০–৩ মাস): ক্লায়েন্ট + প্ল্যান, মাসিক ইনভয়েস, ক্যাশ/bKash পেমেন্ট, MikroTik + RADIUS সিঙ্ক, অটো সাসপেন্ড/রিস্টোর, বেসিক টিকেট, ওয়েব অ্যাডমিন

ফেজ ২ (৩–৫ মাস): ডিভাইস মনিটরিং (SNMP, OLT/ONU), অ্যালার্ট, গ্রাহক অ্যাপ, স্টাফ অ্যাপ, SMS নোটিফিকেশন

ফেজ ৩ (৫–৭ মাস): CRM পাইপলাইন, ফিল্ড সার্ভিস, রিসেলার, অটো আউটেজ টিকেট, অ্যাকাউন্টিং ও রিপোর্ট

ফেজ ৪ (৭+ মাস): স্কেলিং (replica, partition), Juniper/NETCONF, অ্যানমালি ডিটেকশন, AI সাহায্য
### ৯.২ ঝুঁকি

ঝুঁকি | 
প্রভাব | 
মোকাবিলা | 

ডিভাইস ভেন্ডরভেদে SNMP/API অসমান | 
উচ্চ | 
ভেন্ডর-অ্যাডাপ্টার স্তর, ল্যাব/সিমুলেটর টেস্ট | 

প্রোডাকশন রাউটারে ভুল কমান্ট | 
উচ্চ | 
dry-run, স্টেজিং রাউটার, অডিট লগ, রোলব্যাক | 

পেমেন্ট দ্বৈত/মিস | 
উচ্চ | 
idempotency key, webhook রিকনসিলিয়েশন জব | 

ক্লায়েন্ট ডেটা লিক | 
উচ্চ | 
এনক্রিপশন, RBAC, অডিট, অ্যাক্সেস লগ | 

একক সার্ভার/স্থানে সব (রিমোট ব্রাঞ্চের Proxmox) | 
মাঝারি | 
অফ-সাইট ব্যাকআপ, iDRAC/রিমোট অ্যাক্সেস স্থাপন, রানবুক | 

স্কোপ বেড়ে যাওয়া | 
মাঝারি | 
P0/P1/P2 প্রায়োরিটি, ফেজ-গেট | 
### ৯.৩ ওপেন প্রশ্ন

OLT (নির্ধারিত): V-SOL EPON V1600D4-L (৪ পোর্ট) ও V1600D8 (৮ পোর্ট)। ফার্মওয়্যার ভার্সন যেকোনো হতে পারে (মিশ্র); মোট OLT প্রায় ১০০টি।

পেমেন্ট গেটওয়ে: bKash (নির্ধারিত), Merchant অ্যাকাউন্ট আছে। API: Tokenized Checkout; sandbox ও live credential আছে; Nagad পরে P1-এ।

SMS প্রোভাইডার এখনো নেই: বাংলাদেশি বাল্ক SMS গেটওয়ে বাছাই করতে হবে (masking sender ID, বাংলা Unicode, API, ডেলিভারি রিপোর্ট)। প্রোভাইডার-অ্যাডাপ্টার রাখা হবে যাতে পরে বদলানো যায়।

বর্তমান ক্লায়েন্ট প্রায় ১০,০০০। প্রথম বছরে সম্ভাব্য বৃদ্ধি কত?

রিসেলার/সাব-এজেন্ট মডেল লাগবে কিনা, কমিশন কীভাবে?

VAT/ইনভয়েস ফরম্যাটে নিয়ামক (BTRC) বাধ্যবাধকতা কী?

মোবাইল অ্যাপ: React Native নাকি Flutter পছন্দ?
## ১০. ডাটাবেজ ডিজাইন (PostgreSQL)
স্কিমা Django অ্যাপ অনুযায়ী ভাগ করা, প্রতিটি অ্যাপ নিজের টেবিলের মালিক এবং অন্য অ্যাপ শুধু ForeignKey/সার্ভিস ফাংশনে তার ডেটা ব্যবহার করে। এতে ভবিষ্যতে একটি মডিউল বদলালে বাকিগুলো ভাঙে না।
### ১০.১ নামকরণ ও সাধারণ নিয়ম

বিষয় | 
নিয়ম | 

টেবিল নাম | 
<app>_<entity> একবচন snake_case, যেমন billing_invoice, network_device | 

প্রাইমারি কী | 
BIGINT identity id (অভ্যন্তরীণ) + public_id UUID (API/মোবাইলে দেখানো, ধারাবাহিক আইডি ফাঁস হয় না) | 

সময় | 
সব timestamptz (UTC সংরক্ষণ, Asia/Dhaka-এ দেখানো); created_at, updated_at সব টেবিলে | 

টাকা | 
NUMERIC(12,2) ও মুদ্রা BDT; কখনো float নয় | 

স্ট্যাটাস | 
ছোট CHECK/Django choices; পরিবর্তনযোগ্য তালিকা (প্ল্যান টাইপ, টিকেট ক্যাটেগরি) আলাদা lookup টেবিলে | 

সফট ডিলিট | 
গ্রাহক, ডিভাইস, প্ল্যানে deleted_at; আর্থিক রেকর্ড কখনো ডিলিট নয় | 

FK আচরণ | 
আর্থিক ও অডিট টেবিলে ON DELETE PROTECT, শুধু লগ/ক্যাশ ধরনের টেবিলে CASCADE | 

MAC / IP | 
MAC macaddr টাইপে নরমালাইজড, IP inet | 

নমনীয় ডেটা | 
ভেন্ডর-নির্ভর বা কাঁচা পেলোড jsonb (যেমন gateway raw response), তবে সার্চ/ফিল্টারের কলাম আলাদা ফিল্ড | 

অডিট | 
created_by, updated_by + পরিবর্তনের বিস্তারিত audit_log-এ | 

মাইগ্রেশন | 
শুধু Django migrations; প্রোডাকশনে ম্যানুয়াল ALTER নয়; বড় টেবিলে CONCURRENTLY ইনডেক্স, ব্যাকওয়ার্ড-কম্প্যাটিবল ধাপে (কলাম যোগ → ডেটা ব্যাকফিল → পুরনো কলাম সরানো) | 

সিক্রেট | 
পাসওয়ার্ড/টোকেন DB-তে এনক্রিপ্টেড কলামে বা ভল্ট রেফারেন্স হিসেবে; লগে নয় | 
### ১০.২ অ্যাপ অনুযায়ী মডিউল ম্যাপ

Django অ্যাপ | 
দায়িত্ব | 
মূল টেবিল | 

accounts | 
স্টাফ লগইন ও রোল | 
accounts_user, accounts_role, accounts_user_role | 

customers | 
গ্রাহক ও এলাকা | 
customers_customer, customers_document, customers_zone, customers_reseller | 

plans | 
প্ল্যান ও মূল্য | 
plans_plan, plans_plan_price | 

connections | 
ইন্টারনেট সংযোগ | 
connections_connection, connections_mac, connections_status_history | 

network | 
ডিভাইস ও OLT/ONU | 
network_device, network_olt_port, network_onu, network_credential_ref | 

billing | 
ইনভয়েস ও লেজার | 
billing_invoice, billing_invoice_line, billing_ledger_entry, billing_adjustment | 

payments | 
পেমেন্ট ও গেটওয়ে | 
payments_payment, payments_allocation, payments_gateway_txn, payments_webhook_event, payments_idempotency_key | 

crm | 
লিড, টিকেট, ওয়ার্ক অর্ডার | 
crm_lead, crm_ticket, crm_ticket_event, crm_sla_policy, crm_work_order | 

monitoring | 
স্ট্যাটাস, সিগন্যাল, আউটেজ | 
monitoring_device_status_log, monitoring_onu_signal_log, monitoring_radius_session, monitoring_alert, monitoring_incident | 

notifications | 
SMS/পুশ/ইমেইল | 
notifications_template, notifications_message, notifications_provider_config | 

core | 
সেটিং, অডিট, জব | 
core_setting, core_audit_log, core_job_run | 
### ১০.৩ গ্রাহক, প্ল্যান, কানেকশন ও নেটওয়ার্ক

টেবিল | 
মূল কলাম | 
কনস্ট্রেইন্ট / ইনডেক্স | 

customers_customer | 
id, public_id, customer_code, name, phone, email, nid_enc, address, zone_id, reseller_id, status, joined_at, deleted_at | 
unique(customer_code); index(phone), index(zone_id, status); NID এনক্রিপ্টেড | 

customers_zone | 
id, name, parent_id, type (branch/pop/area) | 
self-FK হাইরার্কি; unique(parent_id, name) | 

customers_reseller | 
id, name, phone, commission_pct, parent_id, wallet_balance | 
রিসেলার হাইরার্কি self-FK | 

customers_document | 
id, customer_id, doc_type, file_key, uploaded_by | 
ফাইল অবজেক্ট স্টোরে, DB-তে শুধু key | 

plans_plan | 
id, name, download_kbps, upload_kbps, billing_type (prepaid/postpaid), validity_days, is_active | 
unique(name) | 

plans_plan_price | 
id, plan_id, price, vat_pct, effective_from, effective_to | 
মূল্য ইতিহাস রাখা হয় যাতে পুরোনো ইনভয়েস পুনরুৎপাদনযোগ্য থাকে; (plan_id, effective_from) unique | 

connections_connection | 
id, public_id, customer_id, plan_id, type (pppoe/hotspot/static/onu), pppoe_username, password_ref, static_ip, status, activated_at, billing_day | 
unique(pppoe_username); index(customer_id), index(status); এক গ্রাহকের একাধিক কানেকশন সম্ভব | 

connections_mac | 
id, connection_id, mac (macaddr), is_active, first_seen, last_seen | 
unique(mac) যেখানে is_active = true (partial unique); এক কানেকশনে একাধিক MAC | 

connections_status_history | 
id, connection_id, from_status, to_status, reason, changed_by, changed_at | 
শুধু-যোগ (append-only); সাসপেন্ড/রিস্টোরের কারণ ট্র্যাক | 

network_device | 
id, public_id, type (mikrotik/olt/router/switch), vendor, model, name, mgmt_ip (inet), firmware, zone_id, credential_ref, polling_method (snmp/cli/api), is_active, last_seen | 
unique(mgmt_ip); index(type, zone_id); ~১০০ OLT এখানে | 

network_olt_port | 
id, device_id, port_no, port_type (pon/uplink), max_onu | 
unique(device_id, port_no) | 

network_onu | 
id, connection_id, olt_port_id, onu_index, serial, mac, model, status, registered_at | 
unique(serial); unique(olt_port_id, onu_index) | 

network_credential_ref | 
id, vault_key, kind (snmp/ssh/api), updated_at | 
আসল সিক্রেট ভল্টে; এখানে শুধু রেফারেন্স | 
### ১০.৪ বিলিং ও পেমেন্ট
মূল নীতি: ইনভয়েস ও লেজার কখনো আপডেট/ডিলিট নয়, শুধু নতুন এনট্রি; ভুল শোধরাতে billing_adjustment। পেমেন্টের সত্যতার উৎস গেটওয়ে ট্রানজেকশন + ওয়েবহুক।

টেবিল | 
মূল কলাম | 
কনস্ট্রেইন্ট / ইনডেক্স | 

billing_invoice | 
id, public_id, invoice_no, customer_id, connection_id, period_month (date, মাসের ১ তারিখ), subtotal, vat, discount, total, paid_amount, due_date, status (draft/issued/partial/paid/void), issued_at | 
unique(invoice_no); unique(connection_id, period_month) ডুপ্লিকেট ইনভয়েস রোধ; index(customer_id, status), index(due_date) WHERE status IN (issued, partial) | 

billing_invoice_line | 
id, invoice_id, description, plan_price_id, qty, unit_price, amount | 
প্ল্যান মূল্য স্ন্যাপশট অনুলিপি নয়, plan_price_id রেফারেন্স সহ; সংশোধন বন্ধ | 

billing_adjustment | 
id, customer_id, invoice_id, kind (discount/credit_note/late_fee/waiver), amount, reason, approved_by | 
অনুমোদন বাধ্যতামূলক, PROTECT FK | 

billing_ledger_entry | 
id, customer_id, entry_type (invoice/payment/adjustment/refund), ref_table, ref_id, debit, credit, balance_after, posted_at | 
append-only, আপডেট/ডিলিট ব্লক (DB trigger/permission); index(customer_id, posted_at) | 

payments_payment | 
id, public_id, customer_id, method (cash/bkash/nagad/bank/wallet), amount, received_by, status (pending/success/failed/refunded), paid_at, note | 
index(customer_id, paid_at), index(status) | 

payments_allocation | 
id, payment_id, invoice_id, amount | 
এক পেমেন্ট একাধিক ইনভয়েসে বাঁটা (আংশিক/অগ্রিম সমর্থন); unique(payment_id, invoice_id) | 

payments_gateway_txn | 
id, payment_id, gateway (bkash), bkash_payment_id, trx_id, merchant_invoice_no, agreement_id (tokenized), amount, status, raw_request jsonb, raw_response jsonb, verified_at | 
unique(gateway, trx_id), unique(bkash_payment_id); bKash Execute/Query দিয়ে ভেরিফাই | 

payments_webhook_event | 
id, gateway, event_id, payload jsonb, signature_ok, processed_at, attempts | 
unique(gateway, event_id) ডুপ্লিকেট রোধ; রিপ্লে সুরক্ষা | 

payments_idempotency_key | 
key, scope, request_hash, response jsonb, created_at, expires_at | 
PK(key, scope); TTL ক্লিনআপ জব | 
ব্যালেন্স সবসময় billing_ledger_entry থেকে হিসাব হয়; customers টেবিলে ক্যাশ করা ব্যালেন্স রাখলে তা কেবল পড়ার সহজ ক্যাশ (নির্দিষ্ট সময়ে লেজার থেকে রিকনসিল করা হবে)।
### ১০.৫ CRM, মনিটরিং, নোটিফিকেশন ও সিস্টেম

টেবিল | 
মূল কলাম | 
কনস্ট্রেইন্ট / ইনডেক্স | 

crm_lead | 
id, name, phone, zone_id, source, status, assigned_to, converted_customer_id | 
index(status, assigned_to) | 

crm_ticket | 
id, public_id, ticket_no, customer_id, connection_id, category_id, priority, status, assigned_to, sla_due_at, incident_id, opened_at, closed_at | 
unique(ticket_no); index(status, priority), index(assigned_to, status), index(customer_id) | 

crm_ticket_event | 
id, ticket_id, actor_id, event_type (comment/status/assign/call), body, created_at | 
append-only টাইমলাইন; index(ticket_id, created_at) | 

crm_sla_policy | 
id, category_id, priority, response_min, resolve_min | 
unique(category_id, priority) | 

crm_work_order | 
id, ticket_id, type (install/repair), technician_id, scheduled_at, status, onu_id | 
ফিল্ড অ্যাপের কাজ | 

monitoring_device_status_log | 
device_id, checked_at, is_up, latency_ms, cpu_pct, error | 
মাসিক partition, index(device_id, checked_at DESC) | 

monitoring_onu_signal_log | 
onu_id, sampled_at, rx_power_dbm, tx_power_dbm, status | 
মাসিক partition; শুধু পরিবর্তন হলে সেভ (স্টোরেজ কম) | 

monitoring_radius_session | 
id, connection_id, acct_session_id, nas_ip, framed_ip, mac, started_at, stopped_at, bytes_in, bytes_out, terminate_cause | 
মাসিক partition; unique(acct_session_id, nas_ip); index(connection_id, started_at DESC); FreeRADIUS radacct থেকে সিঙ্ক বা সরাসরি ব্যবহার | 

monitoring_alert | 
id, device_id, onu_id, kind, severity, opened_at, resolved_at, ack_by | 
index(resolved_at) WHERE resolved_at IS NULL | 

monitoring_incident | 
id, olt_port_id, started_at, ended_at, affected_count, ticket_id | 
PON/পোল আউটেজ; প্রভাবিত কানেকশন তালিকা আলাদা টেবিলে (monitoring_incident_connection) | 

notifications_template | 
id, code, channel, language, body | 
unique(code, channel, language); বাংলা/ইংরেজি | 

notifications_message | 
id, customer_id, channel, template_code, to_addr, status, provider_msg_id, attempts, sent_at, error | 
index(status, created_at); ডেলিভারি রিপোর্ট ট্র্যাকিং | 

notifications_provider_config | 
id, provider, kind, is_active, config_ref | 
প্রোভাইডার বদলালে কোড নয়, কনফিগ | 

core_audit_log | 
id, actor_id, action, entity, entity_id, before jsonb, after jsonb, ip, at | 
মাসিক partition, append-only; index(entity, entity_id), index(actor_id, at) | 

core_setting | 
key, value jsonb, updated_by | 
কনফিগ DB-তে, হার্ডকোড নয় | 

core_job_run | 
id, job_name, run_key, started_at, finished_at, status, error | 
unique(job_name, run_key) — মাসিক বিল জব দুইবার চালালেও একবার | 
### ১০.৫.১ সম্পর্ক (সংক্ষিপ্ত)

এক Customer → অনেক Connection → প্রতিটি Connection-এ একটি Plan, অনেক MAC, সাধারণত একটি ONU

ONU → OLT Port → Device (OLT); Customer → Zone → (বাবা Zone)

Connection → অনেক Invoice (মাসভিত্তিক) → অনেক Allocation ← Payment → Gateway Txn

Ticket → Customer/Connection; Incident → অনেক Ticket/Connection
গ্রাহক থেকে কানেকশন, ইনভয়েস ও টিকেট; কানেকশন থেকে MAC ও ONU; ইনভয়েস থেকে অ্যালোকেশন ও পেমেন্ট; ONU থেকে OLT পোর্ট ও ডিভাইস।
তীর পিতা থেকে সন্তানের দিকে। Connection কেন্দ্রে: ইনভয়েস (প্রতি মাসে একটি), ONU ও MAC এর সাথে যুক্ত। Customer-ও Invoice, Payment ও Ticket-এর মালিক, সব সম্পর্ক আঁকা হয়নি।
### ১০.৬ পার্টিশন, রিটেনশন ও রক্ষণাবেক্ষণ

বিষয় | 
নিয়ম | 

পার্টিশন | 
device_status_log, onu_signal_log, radius_session, audit_log মাসিক range partition; নতুন পার্টিশন Celery Beat জবে আগামী ২ মাসের তৈরি (pg_partman বা স্ক্রিপ্ট) | 

রিটেনশন | 
status/signal লগ ৩৬০ দিন কাঁচা, তারপর দৈনিক সারাংশ (*_daily) মাসে সরিয়ে পুরনো পার্টিশন DROP; অডিট ১ বছর; ইনভয়েস/পেমেন্ট স্থায়ী | 

ইনডেক্স শৃঙ্খলা | 
প্রতিটি FK কলামে ইনডেক্স; স্লো কোয়েরি লগ (pg_stat_statements) মাসে একবার রিভিউ; অব্যবহৃত ইনডেক্স সরানো | 

রিপোর্ট কোয়েরি | 
read replica-তে; ভারী রিপোর্ট materialized view (রাতে refresh) | 

ক্যাশ | 
ড্যাশবোর্ড কাউন্টার Redis-এ (TTL + পরিবর্তনে invalidate) | 

মাইগ্রেশন নীতি | 
প্রতি PR-এ মাইগ্রেশন রিভিউ; staging-এ প্রোডাকশন-সাইজ কপিতে টেস্ট; ডেটা মাইগ্রেশন আলাদা (schema vs data) | 

ব্যাকআপ | 
দৈনিক pg_dump/base backup + WAL archiving, অন-সাইট + অফ-সাইট (Drive); মাসিক restore টেস্ট | 

ডকুমেন্টেশন | 
স্কিমার ER ডায়াগ্রাম অটো-জেনারেট (django-extensions graph_models) ও প্রতিটি টেবিলে COMMENT ON / model docstring | 

সাইজ অনুমান | 
~১০,০০০ ক্লায়েন্ট × ১২ ইনভয়েস ≈ ১.২ লক্ষ সারি/বছর; বড় টেবিল লগ (পোলিং সিগন্যাল, সেশন) — তাই পার্টিশনিং ও রিটেনশন প্রথম থেকেই | 
## ১১. কোড স্ট্যান্ডার্ড ও কম্পোনেন্ট আর্কিটেকচার
লক্ষ্য: প্রতিটি পেজ ছোট ছোট স্বাধীন কম্পোনেন্টে ভাগ করা, যাতে একটি অংশ বদলালে বাকিগুলো ভাঙে না, এবং নতুন ডেভেলপার ফাইল খুলেই বুঝতে পারে কোনটি কী করে। এই নিয়ম ওয়েব (React) ও মোবাইল (React Native) দুটোতেই প্রযোজ্য।
### ১১.১ মূল নিয়ম (সব ডেভেলপারের জন্য বাধ্যতামূলক)

বিষয় | 
নিয়ম | 

একটি ফাইল, একটি দায়িত্ব | 
এক ফাইলে এক কম্পোনেন্ট; ফাইলের নাম = কম্পোনেন্টের নাম (InvoiceTable.tsx) | 

আকারের সীমা | 
কম্পোনেন্ট ≤ ১৫০ লাইন, ফাংশন ≤ ৩০ লাইন; সীমা ছাড়ালে ছোট অংশে ভাগ | 

পেজ শুধু জোড়া লাগায় | 
XxxPage ফাইলে বিজনেস লজিক বা সরাসরি API কল নয়; শুধু ছোট কম্পোনেন্ট সাজানো | 

UI আর লজিক আলাদা | 
কম্পোনেন্ট দেখায়, hooks/ ডেটা ও স্টেট আনে, api.ts শুধু HTTP কল করে | 

তিনটি অবস্থা | 
ডেটা দেখানো প্রতিটি কম্পোনেন্টে Loading, Empty, Error হ্যান্ডেল করতে হবে | 

Props সীমিত | 
সর্বোচ্চ ৫–৬টি prop; বেশি হলে কম্পোনেন্ট ভাগ বা গ্রুপ করুন | 

পুনর্ব্যবহার | 
দুই পেজে লাগলে components/-এ সরান; কপি-পেস্ট নিষিদ্ধ | 

হার্ডকোড নয় | 
রং/ফন্ট Tailwind টোকেনে, টেক্সট i18n ফাইলে, স্ট্যাটাস/URL constants ফাইলে | 

ডিপেন্ডেন্সির দিক | 
pages → components → lib; উল্টো নয়; এক পেজ অন্য পেজকে import করবে না | 

নাম | 
কম্পোনেন্ট PascalCase, hook useXxx, handler handleXxx, boolean isXxx/hasXxx | 

কমেন্ট | 
ফাইলের মাথায় এক লাইনে কাজের বর্ণনা; ভেতরে “কী” নয়, “কেন” লিখুন | 

সার্ভার ডেটা | 
সার্ভার থেকে আসা ডেটা TanStack Query-তে (cache, retry, loading), UI স্টেট আলাদা | 
### ১১.২ ওয়েব ফ্রন্টএন্ড ফোল্ডার কাঠামো

### ১১.৩ উদাহরণ: পেজ = ছোট ছোট অংশের সমষ্টি
<
      ]]><
      ]]><
    ]]><
  );
}]]>

<({ month: null, status: 'all' });
  const { data, isLoading, error } = useQuery]]><({
    queryKey: ['invoices', filters],
    queryFn: () => fetchInvoices(filters),
  });

  return { invoices: data ?? [], filters, setFilters, isLoading, error };
}]]>
 formatTaka(row.total) },
  { key: 'status', label: 'অবস্থা', render: (row: Invoice) => ]]>< },
];

interface InvoiceTableProps {
  rows: Invoice[];
  isLoading: boolean;
  error: Error | null;
}

export default function InvoiceTable({ rows, isLoading, error }: InvoiceTableProps) {
  if (isLoading) return ]]><;
  if (error) return ]]><;
  if (rows.length === 0) return ]]><;

  return ]]><;
}]]>
### ১১.৪ ব্যাকএন্ড (Django) কাঠামো ও স্তর
নিয়ম: View পাতলা, Service বিজনেস লজিক রাখে, Selector পড়ার কোয়েরি রাখে। বাইরের ডিভাইস/পেমেন্ট/SMS কল শুধু integrations/ অ্যাডাপ্টারে, যাতে ভেন্ডর বদলালে শুধু এখানেই পরিবর্তন হয়।
<.py
└─ common/                      # বেস মডেল, ইউটিলিটি, কাস্টম এরর]]>

### ১১.৫ মোবাইল (React Native) কাঠামো

মোবাইলেও একই নিয়ম: স্ক্রিন শুধু জোড়া লাগায়, লজিক hook-এ, API/স্টোরেজ services/-এ।
### ১১.৬ কোয়ালিটি গেট ও নতুন ডেভেলপার গাইড

বিষয় | 
রিকোয়ারমেন্ট | 

ফরম্যাট/লিন্ট | 
ফ্রন্টএন্ড/মোবাইল: ESLint + Prettier; ব্যাকএন্ড: ruff + black; pre-commit হুকে অটো চালানো | 

টাইপ | 
ফ্রন্টএন্ড/মোবাইলে TypeScript বাধ্যতামূলক (strict মোড চালু, any নিষিদ্ধ, CI-তে ESLint দিয়ে আটকানো); ব্যাকএন্ডে type hints | 

টেস্ট | 
ব্যাকএন্ড pytest (service/selector), ফ্রন্টএন্ড Vitest + React Testing Library; পেমেন্ট/বিলিংয়ে টেস্ট বাধ্যতামূলক | 

PR নিয়ম | 
এক PR = এক কাজ, ≤ ৪০০ লাইন; কমপক্ষে একজন রিভিউ; CI সবুজ না হলে মার্জ নয় | 

ডকুমেন্টেশন | 
প্রতি অ্যাপ/পেজ ফোল্ডারে ছোট README (কী করে, কীভাবে চালাতে হয়); এপিআই OpenAPI অটো-জেনারেট | 

শেয়ার্ড UI | 
Storybook (P2) — Button, DataTable, StatusBadge ইত্যাদির জন্য | 
নতুন পেজ যোগ করার ১০ ধাপ (বিগিনারদের জন্য):

pages/<নাম>/ ফোল্ডার বানান, ভেতরে components/, hooks/, api.ts

ব্যাকএন্ডে দরকারি serializer/view/URL আগে তৈরি ও টেস্ট করুন

api.ts-এ API কল লিখুন (শুধু HTTP)

hooks/useXxx.ts-এ ডেটা আনা ও স্টেট রাখুন

ছোট কম্পোনেন্ট বানান (টেবিল, ফিল্টার, ডায়ালগ), প্রতিটিতে Loading/Empty/Error

শেয়ার্ড কম্পোনেন্ট আগে components/-এ খুঁজুন, না পেলে নতুন বানান

XxxPage.tsx-এ কম্পোনেন্ট জোড়া লাগান

app/ রাউটারে রুট ও RBAC পারমিশন যোগ করুন

টেস্ট লিখুন ও lint/format চালান

ছোট PR খুলুন, চেকলিস্ট মিলিয়ে দিন
PR চেকলিস্ট (Definition of Done):

কম্পোনেন্ট ≤ ১৫০ লাইন, এক ফাইলে এক দায়িত্ব

পেজে বিজনেস লজিক নেই, সব hook/service-এ

Loading / Empty / Error হ্যান্ডেল করা

হার্ডকোড সিক্রেট/রং/টেক্সট নেই

টেস্ট সবুজ, lint/format পাস

মাইগ্রেশন রিভিউ করা (DB পরিবর্তন হলে)

README/কমেন্ট হালনাগাদ (নতুন পেজ/মডিউল হলে)
## ১২. UI ডিজাইন সিস্টেম ও পুনঃব্যবহারযোগ্য কম্পোনেন্ট লাইব্রেরি
লক্ষ্য: সব পেজ একই ডিজাইন ভাষায়, কাজের কথা মাথায় রেখে সাজানো — যেন একজন ডিজাইনার ও টিম মিলে যত্ন করে বানিয়েছে। প্রতিটি অংশ শুধু একবার বানানো হবে এবং সব জায়গায় ব্যবহার হবে।
### ১২.১ আইকন ও ইমোজি নীতি

ইমোজি নিষিদ্ধ: UI, কোড কমেন্ট, লগ, SMS/ইমেইল টেমপ্লেট, ডকুমেন্টেশন — কোথাও নয়। SMS-এ ইমোজি এনকোডিং বদলে প্রতি SMS-এর অক্ষর সীমা কমায়, খরচ বাড়ায়।

আইকন শুধু Font Awesome: ওয়েবে @fortawesome/react-fontawesome, মোবাইলে @fortawesome/react-native-fontawesome; ফ্রি সেট (solid/regular) শুরুতে। প্রো সেট লাগলে লাইসেন্স যাচাই করে নিতে হবে।

একটি Icon ওয়্যাপার: সবাই আইকন নাম দিয়ে ডাকে (name='invoice'), সরাসরি FontAwesome import নয়। আইকন বদলাতে শুধু এক ফাইল। শুধু ব্যবহৃত আইকন import করা হয়, বান্ডেল ছোট থাকে।

আইকনের সাথে সবসময় টেক্সট লেবেল বা aria-label; শুধু আইকন দিয়ে অর্থ বোঝানো নয়।

ইমোজি নিষেধ প্রতিষ্ঠা স্বয়ংক্রিয়: pre-commit ও CI-তে সোর্স, টেমপ্লেট ও ডকুমেন্টে Unicode \p{Extended_Pictographic} স্ক্যান, পাওয়া গেলে বিল্ড ব্যর্থ।
< {
  name: IconName;
  label?: string;
}

export default function Icon({ name, label, ...rest }: IconProps) {
  return ]]><;
}]]>
### ১২.২ ডিজাইন নীতি: হাতে-গড়া, ডেটা-কেন্দ্রিক অ্যাডমিন টুল

করণীয় | 
পরিহার্য | 

সাইডবার নেভিগেশন, গ্রুপ করা মেনু (গ্রাহক, বিলিং, নেটওয়ার্ক, সাপোর্ট) | 
বাইগ্রেডিয়েন্ট/গ্লাসমর্ফিজম, বড় শডো ও গোল কার্ড সবখানে | 

ঘন ডেটা টেবিল (সারি উচ্চতা ~৪০px), স্টিকি হেডার, ফিল্টার বার, সার্চ | 
বড় হিরো ব্যানার, স্টক চিত্র ও আলাদা কোনো অলঙ্করণ | 

একটি ব্র্যান্ড রং (ISP-র লোগো থেকে) + নিউট্রাল গ্রে; স্ট্যাটাসের জন্য নির্দিষ্ট সবুজ/হলুদ/লাল | 
বহুরঙিন গ্রাডিয়েন্ট, বেগুনি-নীল ডিফল্ট প্যালেট | 

একটি কোণার ব্র্যাডিয়াস (৬ px) ও হালকা বর্ডার; শডো শুধু ডায়ালগে | 
সবকিছু অতি-গোল কার্ড, প্রতি জায়গায় ভিন্ন ব্যাসার্ধ | 

বাস্তব ডেটা ও কাজের ভাষায় টেক্সট (“বিল পরিশোধ করুন”, “ইনভয়েস তৈরি”) | 
জেনেরিক কপি (“Welcome back!”, lorem ipsum), বাড়তি বাক্য | 

স্পেসিং ৪ px গ্রিডে, সব পেজে একই মার্জিন/প্যাডিং | 
পেজের পর পেজে আলাদা গ্যাপ/সাইজ | 

অ্যানিমেশন শুধু অর্থবহ (লোডিং, টোস্ট), ২০০ms-এর কম | 
সাজানোর জন্য ভাসমান/পালস ইফেক্ট | 

বাংলা ফন্ট (Noto Sans Bengali বা Hind Siliguri) + ইংরেজি/সংখ্যায় Inter; সংখ্যা সবসময় ডান-সারিবদ্ধ টেবিলে | 
সাজানো স্ক্রিপ্ট ফন্ট | 

কীবোর্ড ও ফোকাস সমর্থন, কনট্রাস্ট WCAG AA | 
হালকা রংে হালকা টেক্সট | 
রং, স্পেসিং, ফন্ট, ব্রেকপয়েন্ট সব styles/ ফোল্ডারের Tailwind টোকেনে (CSS ভেরিয়েবল) রাখা হবে, যাতে এক জায়গায় বদলালে সব পেজ বদলায়। স্ট্যাটাস রং: সক্রিয় = সবুজ, সাসপেন্ড = হলুদ, ডিসকানেক্ট = লাল, পেন্ডিং = ধূসর।
### ১২.৩ পুনঃব্যবহারযোগ্য কম্পোনেন্ট লাইব্রেরি (components/)
নিয়ম: কম্পোনেন্ট বিজনেস ডেটা জানে না; ডেটা props দিয়ে নেয়। একই কম্পোনেন্ট ওয়েবে বা মোবাইলে আলাদা বানানো হবে নাহলে শেয়ার্ড কোড (ফরম্যাটার, ভ্যালিডেশন, টোকেন) শেয়ার করবে।

কম্পোনেন্ট | 
মূল props / variant | 
ব্যবহারের জায়গা | 

Icon | 
name, label, size | 
সব জায়গায় | 

Button / IconButton | 
variant (primary/secondary/danger/ghost), size, isLoading, leftIcon | 
সব ফরম, হেডার অ্যাকশন | 

PageLayout / PageHeader | 
title, actions, breadcrumbs | 
সব পেজ | 

DataTable | 
columns, rows, isLoading, error, sort, pagination, rowActions, onExport; .Skeleton/.Empty/.Error | 
গ্রাহক, ইনভয়েস, টিকেট, ডিভাইস, লগ | 

FilterBar / SearchBox | 
fields, value, onChange, onReset | 
সব তালিকা পেজ | 

StatusBadge | 
status, tone (স্ট্যাটাসের মাস থেকে) | 
গ্রাহক, ইনভয়েস, টিকেট, ডিভাইস | 

StatCard | 
label, value, trend, icon | 
ড্যাশবোর্ড | 

FormField + TextInput/Select/DatePicker/PhoneInput | 
label, error, hint, required | 
সব ফরম | 

Dialog / ConfirmDialog | 
title, onConfirm, danger | 
সাসপেন্ড, মুছে ফেলা, পেমেন্ট | 

Tabs / Pagination | 
items, value, onChange | 
ডিটেইল পেজ, তালিকা | 

EmptyState / ErrorState / Skeleton | 
message, action | 
সব ডেটা কম্পোনেন্ট | 

Toast | 
tone, message | 
সফল/ব্যর্থ বার্তা | 

Money / DateText / MacText | 
value | 
টাকা (BDT), তারিখ (Asia/Dhaka), MAC ফরম্যাট — সব জায়গায় একই ফরম্যাট | 

PermissionGate | 
permission, fallback | 
RBAC অনুযায়ী বাটন/সেকশন লুকানো | 
< = {
  active: { label: 'সক্রিয়', tone: 'success' },
  suspended: { label: 'সাসপেন্ড', tone: 'warning' },
  disconnected: { label: 'সংযোগ বিচ্ছিন্ন', tone: 'danger' },
  pending: { label: 'অপেক্ষমাণ', tone: 'neutral' },
};

export default function StatusBadge({ status }: { status: string }) {
  const { label, tone } = STATUS_MAP[status] ?? { label: status, tone: 'neutral' };
  return ]]><{label}]]><;
}]]>
### ১২.৪ পেজ টেমপ্লেট (নতুন পেজ মানে এই চারটির একটি)

টেমপ্লেট | 
কাঠামো | 
উদাহরণ | 

তালিকা পেজ | 
PageHeader + FilterBar + DataTable + Pagination | 
গ্রাহক, ইনভয়েস, টিকেট | 

ডিটেইল পেজ | 
PageHeader + সারাংশ কার্ড + Tabs (তথ্য/বিল/ডিভাইস/টিকেট) | 
গ্রাহক প্রোফাইল | 

ফরম পেজ | 
PageHeader + FormField গ্রুপ + সেভ/বাতিল বার | 
নতুন গ্রাহক, প্ল্যান | 

ড্যাশবোর্ড | 
PageHeader + StatCard সারি + তালিকা/চার্ট | 
অ্যাডমিন, NOC | 
### ১২.৫ ব্র্যান্ডিং: Rajamehar Online
লোগো ও রং আপনার দেওয়া লোগো থেকে: কমলা (ওয়াই-ফাই আইকন, ক্যাবল, Online), গাঢ় নেভি-কালো (গোল লোগোর পটভূমি), সাদা ও নীল (RJ45 কানেক্টর)। ট্যাগলাইন: সংযুক্ত থাকুন, এগিয়ে চলুন। প্রতিটি রং টোকেন হিসেবে styles/-এ থাকবে, কোথাও হেক্স কোড সরাসরি বসবে না।

টোকেন | 
ব্যবহার | 
মান (লোগো থেকে আনুমানিক) | 

brand-orange | 
সক্রিয় মেনু সূচক, আইকন, হাইলাইট, বড় উপাদান | 
#F26522 | 

brand-orange-strong | 
লেখাসহ বাটন ও লিংক (সাদা লেখায় AA কনট্রাস্টের জন্য গাঢ়) | 
#C2410C | 

brand-navy | 
সাইডবার ও টপবার পটভূমি | 
#0A0F1F | 

brand-blue | 
তথ্য, লিংক হোভার, চার্টের দ্বিতীয় রং | 
#2E3A9E | 

surface / surface-muted | 
কার্ড ও পেজের পটভূমি | 
সাদা / হালকা ধূসর | 

border / text / text-muted | 
বর্ডার ও লেখা | 
ধূসরের ধাপ | 

success / warning / danger | 
স্ট্যাটাস | 
সবুজ / হলুদ / লাল | 
আনুমানিক মান ছবি দেখে নেওয়া; চূড়ান্ত হেক্স ও SVG ভেক্টর লোগো ফাইল থেকে নিশ্চিত করতে হবে। কমলা সাদা পটভূমিতে ছোট লেখায় পড়তে কষ্ট হয়, তাই লেখাযুক্ত উপাদানে brand-orange-strong ব্যবহার হবে।
#### ১২.৫.১ রঙের প্যালেট (সব পেজের জন্য একটাই)
স্ক্রিনশটের ছয়টি প্যালেট থেকে ভূমিকা অনুযায়ী রং বেছে একটি সিস্টেম বানানো হয়েছে। সব রং styles/tokens ও Tailwind config-এ থাকবে; কম্পোনেন্টে সরাসরি হেক্স লেখা নিষেধ। হেক্স মান ছবি দেখে নেওয়া আনুমানিক, ডিজাইন রিভিউতে চূড়ান্ত করতে হবে।

ভূমিকা | 
টোকেন | 
হেক্স | 
কোথায় ব্যবহার | 

প্রধান | 
primary | 
#08648A | 
প্রাইমারি বাটন, লিংক, সক্রিয় ট্যাব, সাইডবার ব্যাকগ্রাউন্ড | 

প্রধান (মাঝারি) | 
primary-500 | 
#4D8DB9 | 
হোভার, চার্টের দ্বিতীয় রেখা, আইকন | 

প্রধান (হালকা) | 
primary-200 | 
#96D6FF | 
নির্বাচিত সারির ব্যাকগ্রাউন্ড, ইনফো ব্যাজ | 

পেজ ব্যাকগ্রাউন্ড | 
surface-page | 
#FEF9F2 | 
পেজের পটভূমি; কার্ড ও টেবিল থাকবে সাদা | 

হাইলাইট | 
cream | 
#FEEFC6 | 
নোটিশ বক্স, খালি অবস্থার ছবির পটভূমি | 

অ্যাকসেন্ট | 
accent | 
#D78326 | 
লোগো-সংলগ্ন অ্যাকসেন্ট, সক্রিয় মেনুর দাগ, গুরুত্বপূর্ণ সংখ্যার নিচের দাগ (সাদা পটভূমিতে ছোট লেখায় নয়) | 

সফল | 
success / success-text | 
#4B953D / #19614B | 
পেইড, অ্যাক্টিভ ব্যাজ; লেখার জন্য গাঢ় সবুজ | 

সতর্ক | 
warning | 
#F5B52F | 
ডিউ, সাসপেন্ড ব্যাজ (লেখা গাঢ় রঙে) | 

বিপদ | 
danger | 
#D6361E | 
ওভারডিউ, বিচ্ছিন্ন, মুছে ফেলা বাটন | 

নিরপেক্ষ ট্যাগ | 
muted | 
#87A281 / #B8CEB4 | 
পেন্ডিং, ড্রাফট, নিষ্ক্রিয় ট্যাগ | 

হালকা গোলাপি | 
blush | 
#F6E3E8 | 
রিমাইন্ডার, নোটিফিকেশনের হালকা পটভূমি | 

চার্ট ক্যাটাগরি | 
chart-1..6 | 
#08648A, #D78326, #4B953D, #825D98, #82436E, #87A281 | 
ড্যাশবোর্ড চার্ট, একটি চার্টে সর্বোচ্চ ৬টি সিরিজ | 
নিয়ম:

পেজের ৯০% নিরপেক্ষ (সাদা, ধূসর, ক্রিম); রং শুধু অর্থ বোঝাতে। এক ভিউতে প্রাইমারি বাটন একটি।

লেখা ও বর্ডারের জন্য নিরপেক্ষ ধূসর স্কেল প্যালেটের বাইরে আলাদা টোকেনে থাকবে।

স্ট্যাটাসের রং শুধু StatusBadge ও StatusCell থেকে আসবে; রঙের সঙ্গে সবসময় লেখাও থাকবে (রংকানা ব্যবহারকারীর জন্য)।

সাদা বা ক্রিম পটভূমিতে ছোট লেখার জন্য primary, success-text, danger ব্যবহার করুন; accent, warning, primary-200 লেখার রং হিসেবে নয়।

প্রতিটি রং জোড়া WCAG AA (৪.৫:১) পরীক্ষা করে রিভিউয়ের আগে নিশ্চিত করতে হবে।

বেগুনি প্যালেট (#4B2162, #C6A5DC) আপাতত ব্যবহার নেই; ভবিষ্যতে ডার্ক মোডের জন্য সংরক্ষিত।
লোগো ব্যবহার:

সাদা পটভূমির ব্যবহারে (ইনভয়েস PDF, লগইন পেজের কার্ড) আনুভূমিক লোগো (নেভি Raj লেখা সংস্করণ)

সাইডবার ও অ্যাপ স্প্ল্যাশে গাঢ় পটভূমির গোল লোগো; ফেভিকন ও অ্যাপ আইকনেও গোল লোগো

ট্যাগলাইন শুধু লগইন পেজ ও মোবাইল স্প্ল্যাশে, ভেতরের পেজে নয়

লোগো ফাইল assets/brand/ এ SVG আকারে, একটি Logo কম্পোনেন্ট থেকে সব জায়গায় (variant: light, dark, mark)

সাইডবার সবসময় নেভি, কনটেন্ট এলাকা হালকা; ডার্ক মোড P2
### ১২.৬ টেবিল টেমপ্লেট: ছোট ছোট কম্পোনেন্টে ভাগ করা DataTable পরিবার
প্রজেক্টের প্রায় প্রতিটি পেজ তালিকা (গ্রাহক, ইনভয়েস, পেমেন্ট, টিকেট, ডিভাইস, ONU, সেশন, অডিট লগ)। তাই টেবিল একবার বানিয়ে সব জায়গায় ব্যবহার হবে। নতুন পেজে শুধু কলাম তালিকা লিখতে হবে, টেবিলের কোড নয়।
ডিজাইন স্পেক (সব টেবিলে এক): সারি উচ্চতা ৪০px, স্টিকি হেডার, হোভারে হালকা ধূসর, সংখ্যা ডানে ও tabular-nums, প্রথম কলাম লিংক, অ্যাকশন ডানে আইকন-বাটন (Font Awesome) ও টুলটিপ, জেব্রা স্ট্রাইপ নেই, হেডার ব্যাকগ্রাউন্ড surface-muted, বর্ডার border, আলাদা কোনো শ্যাডো নেই।
<, TableState — সব টেবিলের শেয়ার্ড টাইপ
├─ useTableState.ts         # পাতা/সর্ট/ফিল্টার URL query-র সাথে সিঙ্ক
└─ index.ts]]>
কলাম সংজ্ঞা (প্রতি পেজে শুধু এই ফাইলটি লেখা হয়):
<[] = [
  { key: 'customer_code', label: 'কোড', sortable: true,
    cell: (row) => ]]>< },
  { key: 'name', label: 'নাম', sortable: true },
  { key: 'phone', label: 'ফোন', cell: (row) => ]]>< },
  { key: 'zone', label: 'এলাকা' },
  { key: 'status', label: 'অবস্থা', cell: (row) => ]]>< },
  { key: 'actions', label: '', align: 'right',
    cell: (row) => ]]>< },
];]]>
<
      ]]><
      ]]><
    ]]><
  );
}]]>
<<<-]]><;
  return ]]><{value.toFixed(1)} dBm]]><;
}]]>
কোন পেজ কোন ঘর ব্যবহার করে (পুনঃব্যবহারের ম্যাপ):

পেজ | 
কলাম → ঘরের ধরন | 

গ্রাহক | 
কোড (Link), নাম (Text), ফোন (Phone), এলাকা (Text), অবস্থা (Status), অ্যাকশন (Actions) | 

ইনভয়েস | 
নং (Link), গ্রাহক (Link), মাস (Date), মোট (Money), বকেয়া (Money), মেয়াদ (Date), অবস্থা (Status) | 

পেমেন্ট | 
সময় (Date), গ্রাহক (Link), মাধ্যম (Text), পরিমাণ (Money), trxID (Mono), অবস্থা (Status) | 

টিকেট | 
নং (Link), গ্রাহক (Link), ধরন (Text), অগ্রাধিকার (Status), SLA (RelativeTime), অবস্থা (Status) | 

ডিভাইস | 
নাম (Link), ধরন (Text), IP (Mono), শেষ দেখা (RelativeTime), অবস্থা (Status) | 

ONU | 
সিরিয়াল (Mono), OLT পোর্ট (Text), সিগন্যাল (Signal), অবস্থা (Status) | 

সেশন | 
ইউজার (Link), IP (Mono), MAC (Mac), শুরু (Date), ডেটা (Bytes) | 

অডিট লগ | 
সময় (Date), ইউজার (Text), কাজ (Text), বস্তু (Mono) | 
নিয়ম: নতুন ঘরের ধরন লাগলে আগে cells/-এ বানিয়ে, তারপর কলামে ব্যবহার করা। পেজ ফোল্ডারে টেবিলের কোনো স্টাইল বা <table> ট্যাগ থাকবে না। মোবাইলে একই কলাম তালিকা FlatList-এর কার্ড সারিতে (ListRow) রূপান্তরিত হবে।
### ১২.৭ রেসপন্সিভ ডিজাইন (মোবাইল-ফার্স্ট)
প্রতিটি পেজ ৩৬০px চওড়া ছোট অ্যান্ড্রয়েড ফোন থেকে ১৯২০px ডেস্কটপ পর্যন্ত ঠিকমতো কাজ করবে। স্টাফ ও টেকনিশিয়ান ফোনে, অ্যাডমিন ও NOC ডেস্কটপে কাজ করে, তাই দুটোই সমান গুরুত্বপূর্ণ। ডিজাইন ছোট স্ক্রিন থেকে শুরু হয়ে বড় স্ক্রিনে বাড়ে।

ব্রেকপয়েন্ট | 
প্রস্থ | 
আচরণ | 

ডিফল্ট (মোবাইল) | 
< 640px | 
এক কলাম, সাইডবার ড্রয়ার, টেবিল কার্ড তালিকা, ডায়ালগ ফুল-স্ক্রিন শিট | 

sm | 
≥ 640px | 
বড় ফোন, ফর্ম দুই কলামে যাওয়া শুরু | 

md | 
≥ 768px | 
ট্যাবলেট: সাইডবার আইকন রেইল (৬৪px), টেবিল দেখা যায় | 

lg | 
≥ 1024px | 
সাইডবার পূর্ণ (২৪০px), টেবিলের সব কলাম | 

xl | 
≥ 1280px | 
কনটেন্টের সর্বোচ্চ প্রস্থ সীমিত, বাড়তি জায়গা ফাঁকা | 
পেজের অংশ অনুযায়ী আচরণ:

অংশ | 
মোবাইল | 
ডেস্কটপ | 

সাইডবার (PageLayout) | 
হ্যামবার্গার বাটনে ড্রয়ার | 
সবসময় দৃশ্যমান | 

DataTable | 
প্রতিটি সারি একটি কার্ড (ListRow), শুধু অগ্রাধিকার ১ ও ২ কলাম | 
পূর্ণ টেবিল | 

FilterBar | 
একটি ফিল্টার বাটন, নিচ থেকে ওঠা শিটে ফিল্টার | 
ইনলাইন সারিতে | 

FormField গ্রুপ | 
এক কলাম, ফিল্ড ফুল-উইডথ | 
দুই কলাম | 

Dialog | 
ফুল-স্ক্রিন শিট | 
কেন্দ্রে মডাল | 

StatCard গ্রিড | 
১ কলাম | 
২ কলাম (sm), ৪ কলাম (lg) | 

ফর্মের সেভ/বাতিল | 
স্ক্রিনের নিচে স্টিকি বার | 
ফর্মের নিচে সাধারণ সারি | 

Tabs | 
অনুভূমিক স্ক্রল | 
সব ট্যাব দৃশ্যমান | 
টেবিলে কলাম অগ্রাধিকার: প্রতিটি কলামে priority থাকবে। অগ্রাধিকার ১ সবসময় দেখাবে, ২ md থেকে, ৩ lg থেকে। অনুভূমিক স্ক্রল শুধু অডিট লগের মতো চওড়া টেবিলে ব্যতিক্রম হিসেবে।
<[] = [
  { key: 'invoice_no', label: 'নং', priority: 1, cell: (row) => ]]>< },
  { key: 'total', label: 'মোট', priority: 1, cell: (row) => ]]>< },
  { key: 'status', label: 'অবস্থা', priority: 1, cell: (row) => ]]>< },
  { key: 'period_month', label: 'মাস', priority: 2, cell: (row) => ]]>< },
  { key: 'due_date', label: 'মেয়াদ', priority: 3, cell: (row) => ]]>< },
];]]>
<{children}]]><;
}]]>
মোবাইল ব্যবহারযোগ্যতা:

স্পর্শের জায়গা ন্যূনতম ৪৪×৪৪px; বাটনের মাঝে ৮px ফাঁক

ইনপুটের ফন্ট ১৬px বা বেশি (iOS-এ অটো জুম এড়াতে)

ফোনের জন্য সঠিক কীবোর্ড (inputMode='numeric' ফোন ও টাকার জন্য)

ধীর নেটওয়ার্কে কাজ করবে: প্রথম লোডে জাভাস্ক্রিপ্ট ≤ ২০০KB (gzip), রুট ভিত্তিক কোড স্প্লিটিং, ছবি lazy load, স্কেলেটন দেখানো

ইনভয়েস ও রিসিট প্রিন্ট স্টাইল: A4 ও ছোট থার্মাল রিসিট (৫৮/৮০mm), প্রিন্টে সাইডবার ও বাটন লুকানো

হাইড্রেশন ও স্ক্রল ঝাঁকুনি এড়াতে ছবি ও টেবিলে নির্দিষ্ট উচ্চতা/স্কেলেটন
পরীক্ষার ডিভাইস ম্যাট্রিক্স: ৩৬০×৬৪০ (ছোট অ্যান্ড্রয়েড), ৩৯০×৮৪৪ (আধুনিক ফোন), ৭৬৮×১০২৪ (ট্যাবলেট), ১৩৬৬×৭৬৮ (সাধারণ ল্যাপটপ), ১৯২০×১০৮০ (ডেস্কটপ)। প্রতিটি পেজ এই পাঁচটিতে PR-এর আগে দেখে নিতে হবে।
### ১২.৮ সরল কিন্তু সুন্দর: সংযম নীতি
সৌন্দর্য আসবে সংযম ও ধারাবাহিকতা থেকে, অলংকরণ থেকে নয়। একজন যত্নশীল ডেভেলপার ও ডিজাইনারের কাজের মতো দেখাবে, কারণ সব পেজে একই নিয়ম।

বিষয় | 
নিয়ম | 

লেখার আকার | 
মাত্র পাঁচটি: ১২ (সহায়ক), ১৪ (সাধারণ), ১৬ (ইনপুট/গুরুত্বপূর্ণ), ২০ (সেকশন), ২৪ (পেজ শিরোনাম) | 

ওজন | 
দুটি: সাধারণ ও মাঝারি-গাঢ় (শিরোনাম ও লেবেল) | 

ফাঁকা জায়গা | 
৪px গ্রিড; ৪, ৮, ১২, ১৬, ২৪, ৩২ ছাড়া অন্য মান নয় | 

রং | 
নিউট্রাল গ্রে ৯০% জায়গায়, কমলা শুধু মূল অ্যাকশন ও সক্রিয় অবস্থায়, স্ট্যাটাস রং শুধু স্ট্যাটাসে | 

বাটন | 
প্রতি ভিউতে একটি প্রাইমারি বাটন; বাকি সেকেন্ডারি/ঘোস্ট | 

কোণ ও ছায়া | 
একটি রেডিয়াস (৬px), একটি হালকা ছায়ার স্তর (শুধু ড্রপডাউন ও ডায়ালগে) | 

লেআউট | 
বাম-সারিবদ্ধ, লেবেল ইনপুটের উপরে, মাঝখানে সাজানো হিরো ব্যানার নেই | 

আইকন | 
কেবল যেখানে অর্থ স্পষ্ট করে (মেনু, অ্যাকশন বাটন); প্রতিটি লেবেলের পাশে আইকন নয় | 

ভাষা | 
ছোট, সরাসরি বাংলা (বিল পরিশোধ করুন); যেখানে গ্রাহক ইংরেজি প্রযুক্তি শব্দ চেনে (MAC, IP) সেটাই রাখা | 

অবস্থা | 
প্রতিটি পেজে লোডিং, ফাঁকা, ত্রুটি অবস্থা সত্যিকারের বার্তা সহ; লুকানো ভাঙা অবস্থা নেই | 

ধারাবাহিকতা | 
একই কাজ সব পেজে একই জায়গায় ও একই নামে (যেমন সেভ সবসময় নিচে ডানে) | 
রেসপন্সিভ ও সংযম চেকলিস্ট (প্রতি PR):

৩৬০px ও ১৩৬৬px-এ দেখা হয়েছে, অনুভূমিক স্ক্রল নেই (অডিট লগ ছাড়া)

সব স্পর্শ লক্ষ্য ≥ ৪৪px, ইনপুট ফন্ট ≥ ১৬px

টেবিল priority সেট করা, মোবাইলে কার্ড তালিকা কাজ করছে

শুধু নির্ধারিত লেখার আকার, ফাঁকা মান ও রং টোকেন ব্যবহার

এক ভিউতে একটি প্রাইমারি বাটন, আলংকারিক উপাদান নেই

লোডিং/ফাঁকা/ত্রুটি অবস্থা আছে, কপি বাস্তব ও সংক্ষিপ্ত
### ১২.৯ অ্যানিমেশন ও মোশন
নীতি: অ্যানিমেশন সাজানোর জন্য নয়, অবস্থা বদলের অর্থ বোঝানোর জন্য। প্রতিটি পেজে একই মোশন ভাষা ব্যবহার হবে, তাই প্রজেক্টটি পরিচিত ও স্বতন্ত্র লাগবে, অথচ সংযম নীতি (§১২.৮) ভাঙবে না।
মোশন টোকেন (styles/motion.css; কম্পোনেন্টে সরাসরি সময় লেখা নিষেধ):

কোথায় কী অ্যানিমেশন:

স্থান | 
অ্যানিমেশন | 
সময় | 

পেজ বদল | 
কনটেন্ট হালকা ওপরে উঠে ফেড-ইন (৮px), সাইডবার স্থির | 
base | 

ড্যাশবোর্ড স্ট্যাট কার্ড | 
সংখ্যা ০ থেকে গুনে ওঠে (AnimatedNumber), কার্ড একটার পর একটা ৪০ms দেরিতে | 
slow | 

টেবিল লোডিং | 
TableSkeleton শিমার (বাঁ থেকে ডানে আলো) | 
১.৫s লুপ | 

টেবিল সারি | 
নতুন ডেটা এলে প্রথম ১০টি সারি ২০ms ব্যবধানে ফেড-ইন; এর বেশি নয় | 
base | 

সারি নির্বাচন | 
ব্যাকগ্রাউন্ড primary-200-এ নরম বদল; BulkActionBar নিচ থেকে স্লাইড | 
fast / base | 

অনলাইন/অফলাইন স্ট্যাটাস | 
সিগন্যাল পালস: অনলাইন ONU-র ডটে ধীরে ছড়ানো বৃত্ত, অফলাইনে স্থির লাল ডট। এটিই প্রজেক্টের স্বাক্ষর মোশন | 
২s লুপ | 

ONU সিগন্যাল বার | 
মান বদলালে বারের দৈর্ঘ্য ও রং নরমভাবে বদলায় | 
slow | 

বাটন | 
চাপলে scale(0.98); সাবমিটে ভেতরে স্পিনার, লেখা একই জায়গায় | 
fast | 

ফর্ম ভুল | 
ঘরে হালকা শেক (৪px, ২ বার) ও লাল বর্ডার ফেড-ইন | 
base | 

ড্রয়ার / শিট / ডায়ালগ | 
স্লাইড + ব্যাকড্রপ ফেড; মোবাইলে নিচ থেকে শিট, ডেস্কটপে মাঝখানে স্কেল ০.৯৫ থেকে ১ | 
slow | 

টোস্ট | 
ডান-ওপর থেকে স্লাইড-ইন, ৫s পরে নিজে বেরোবে | 
base | 

পেমেন্ট সফল | 
সবুজ টিক চিহ্নের রেখা আঁকা (SVG stroke), তারপর ইনভয়েসের স্ট্যাটাস ব্যাজ রং বদলায় | 
slow | 

চার্ট | 
প্রথম লোডে রেখা/বার বাঁ থেকে বা নিচ থেকে আঁকা, ডেটা বদলালে নরম রূপান্তর | 
slow | 

ফিল্টার শিট ও ড্রপডাউন | 
ফেড + ৪px নিচে নামা | 
base | 

আইকন বাটন | 
হোভারে নরম রং বদল; ঘোরানো বা লাফানো আইকন নিষিদ্ধ | 
fast | 
কারিগরি নিয়ম:

শুধু transform ও opacity অ্যানিমেট হবে; width, height, top, left নয় (ল্যাগ হয়)।

আগে CSS/Tailwind। জটিল ক্ষেত্রে (ড্রয়ার, তালিকার প্রবেশ/প্রস্থান) শুধু motion (Framer Motion) লাইব্রেরি, সবই components/motion/-এর ছোট র‍্যাপারে।

র‍্যাপারগুলো: Reveal (ফেড-আপ), Stagger (ক্রমে আসা), AnimatedNumber, SignalPulse, Collapse। পেজে সরাসরি motion.div লেখা নিষেধ।

অন্তহীন লুপ কেবল দুইটি: শিমার ও সিগন্যাল পালস। একসঙ্গে স্ক্রিনে ২০টির বেশি পালস থাকলে স্থির ডট (১০০ OLT-র তালিকার জন্য)।

পেজ বদলে, তালিকায় ও চার্টে অ্যানিমেশন দেখার সময় ক্লিক আটকে থাকবে না; ব্যবহারকারী চাইলেই মোশন বাদ দিতে পারবে।

মোট অ্যানিমেশন লাইব্রেরি যোগে অতিরিক্ত JS <= ২০KB gzip; বাজেটের (§১২.৭) ভেতরে থাকতে হবে।

ধীর ফোনে (পরীক্ষার ডিভাইস তালিকা) ৬০fps-এর কাছাকাছি না থাকলে ওই অ্যানিমেশন সরানো হবে।
ছোট উদাহরণ (components/motion/AnimatedNumber.tsx):
 {
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduce) return setShown(value);
    const start = performance.now();
    let frame = 0;
    const tick = (now: number) => {
      const t = Math.min((now - start) / 600, 1);
      setShown(Math.round(value * (1 - Math.pow(1 - t, 3))));
      if (t ]]>< cancelAnimationFrame(frame);
  }, [value]);

  return ]]><{shown.toLocaleString('bn-BD')}]]><;
}]]>
মোবাইল অ্যাপ: একই সময় ও রূপ, react-native-reanimated দিয়ে (UI থ্রেডে চলে)। স্ক্রিন বদলে নেটিভ নেভিগেশনের ডিফল্ট ট্রানজিশন; পুল-টু-রিফ্রেশ ও বটম শিট নেটিভ আচরণের মতো।
### ১২.১০ গ্রহণযোগ্যতার শর্ত

কোথাও ইমোজি নেই (CI স্ক্যান পাস)

সব আইকন Icon কম্পোনেন্ট দিয়ে, Font Awesome থেকে

সব পেজ চারটি টেমপ্লেটের একটি থেকে তৈরি, নতুন রং/ফন্ট হার্ডকোড নয়

নতুন কম্পোনেন্ট বানানোর আগে components/-এ আরেকটি স্বরূপ খুঁজে দেখা হয়েছে

সব পেজে বাংলা ও ইংরেজি পরীক্ষা (i18n), মোবাইল ও ডেস্কটপ রেসপনসিভ চেক

ডিজাইন রিভিউ: মানুষ ডিজাইনার/লিড ডেভেলপার প্রতি রিলিজে স্ক্রিনশট রিভিউ করবেন