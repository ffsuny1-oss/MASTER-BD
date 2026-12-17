# MASTER BD — phone-friendly starter project

এই প্রজেক্টটি তোমার আগের `master_shop_bd_customer_view.html` ফাইলের অরেঞ্জ-সাদা ডিজাইনকে ভিত্তি করে Flask + SQL database-এ সাজানো হয়েছে। পুরোনো HTML ব্যাকআপ হিসেবে `original_customer_view_backup.html` রাখা আছে।

## এখন যা কাজ করে
- কাস্টমার রেজিস্ট্রেশন ও লগইন; পাসওয়ার্ড hash করে সংরক্ষণ।
- আলাদা Admin Dashboard; সার্ভার-সাইড role check, সাধারণ কাস্টমার `/admin` খুলতে পারবে না।
- পণ্য যোগ, ছবি আপলোড (PNG/JPG/JPEG/WEBP; সর্বোচ্চ ৫ MB), পণ্য লুকানো।
- পণ্য সার্চ/ক্যাটাগরি, কার্ট, Cash on Delivery অর্ডার।
- কাস্টমার নিজের অর্ডার ও অ্যাডমিন সব অর্ডার দেখতে/স্ট্যাটাস বদলাতে পারে।
- CSRF সুরক্ষা, password hashing, server-side stock check।

## গুরুত্বপূর্ণ সীমাবদ্ধতা
- এটি প্রথম কার্যকর MVP, পূর্ণাঙ্গ বাণিজ্যিক স্টোর নয়। পেমেন্ট গেটওয়ে, রিভিউ/রেটিং, উইশলিস্ট, কুপন/ডিসকাউন্ট, একাধিক ছবি, ডেলিভারি চার্জ সেটিংস, ইমেইল/SMS নোটিফিকেশন এখনো যোগ করা হয়নি।
- লোকাল আপলোড ফোল্ডার ডেভেলপমেন্টে কাজ করে। Render-এর সাধারণ ephemeral filesystem-এ deploy করলে uploaded ছবি restart/deploy-এর পর হারাতে পারে। লাইভ ব্যবহারের আগে Cloudinary বা Supabase Storage-এর মতো persistent object storage যুক্ত করতে হবে।
- প্রথম অ্যাডমিন তৈরি করতে `ADMIN_EMAIL` ও `ADMIN_PASSWORD` environment variables সেট করতে হবে। এগুলো GitHub-এ কখনো commit করবে না।
- `SECRET_KEY`-কে অবশ্যই দীর্ঘ, random এবং গোপন মানে বদলাতে হবে।
- `DATABASE_URL`-এ PostgreSQL connection string দাও। সেট না থাকলে লোকালি SQLite ব্যবহার হবে।

## লোকালি চালানো (Termux/Android)
1. Python 3 ইনস্টল করে প্রজেক্ট ফোল্ডারে প্রবেশ করো।
2. `pip install -r requirements.txt`
3. Environment variables সেট করো: `SECRET_KEY`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`; PostgreSQL না থাকলে `DATABASE_URL` বাদ দিতে পারো।
4. `python app.py`
5. একই ফোনের ব্রাউজারে `http://127.0.0.1:5000` খোলো।

## GitHub ও Render-এ প্রকাশ
1. ZIP extract করে পুরো `MASTER-BD` ফোল্ডারের ফাইল GitHub repository-তে upload করো। `.env` বা বাস্তব password upload করবে না।
2. Render-এ New Web Service তৈরি করে GitHub repository connect করো। Build command: `pip install -r requirements.txt`; Start command: `gunicorn app:app`।
3. Render-এ PostgreSQL database তৈরি করে তার Internal Database URL `DATABASE_URL` environment variable-এ বসাও।
4. Environment-এ `SECRET_KEY`, `ADMIN_EMAIL`, `ADMIN_PASSWORD` যোগ করো। Password কমপক্ষে ১৬ অক্ষরের অনন্য রাখো।
5. Deploy শেষ হলে ওয়েবসাইটে customer account খুলে পরীক্ষা করো; admin account environment variable থেকে তৈরি হবে।
6. লাইভে ছবি রাখতে Cloudinary/Supabase Storage integration যোগ করো; শুধু Render-এর local `static/uploads`-এর ওপর নির্ভর করো না।

## Admin
প্রথম admin তৈরি হওয়ার পর `/admin` এ যাও। অ্যাডমিনের পাসওয়ার্ড কোনো HTML বা JavaScript-এ রাখা হয়নি।
