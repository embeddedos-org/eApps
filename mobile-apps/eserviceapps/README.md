# eServiceApps (EoSuite)

One Flutter app with social, ride, travel and delivery-tracking modules, backed by
Firebase. The Dart package is named `eosuite`.

> **Status:** the app does not build yet. Its screens import `lib/core/` (theme,
> providers, router, shared widgets), which is not in this repository
> ([#177](https://github.com/embeddedos-org/eApps/issues/177)).

## Contents

| Path | What is there |
|---|---|
| `lib/main.dart`, `lib/app.dart` | Entry point and app shell |
| `lib/features/esocial/` | Feed, comments, groups, stories, chat, dating |
| `lib/features/eride/` | Ride booking, tracking, history, driver dashboard |
| `lib/features/etravel/` | Transport search and bookings |
| `lib/features/etrack/` | Parcel tracking |
| `lib/features/` (others) | Admin, auth, home, notifications, onboarding, settings, wallet |
| `test/` | Unit tests for the fare calculation and the post model |
| `firebase.json`, `firestore.rules`, `firestore.indexes.json` | Firestore configuration |

The product plan is in [ESERVICEAPPS-README.md](ESERVICEAPPS-README.md).

## Run

You need the Flutter SDK and a Firebase project configured for the app. Once
`lib/core/` is available:

```bash
cd mobile-apps/eserviceapps
flutter pub get
flutter test
flutter run
```

## Origin

Merged from [embeddedos-org/eServiceApps](https://github.com/embeddedos-org/eServiceApps).
No workflow in this repository builds or releases this app.
