# 🔗 Shared Code

JavaScript modules shared by the EoS app categories. One fix here benefits every platform that imports them.

## Structure

```
shared/
└── js/               # ES modules (browser, Node, Electron)
    ├── auth.js       # Authentication helpers: EosAuth
    ├── api.js        # API client: EosApiClient (uses auth.js)
    └── utils.js      # Common utilities
```

## Usage

Import a module by its path. From the root of the repository:

```js
import auth from './shared/js/auth.js';
import api from './shared/js/api.js';
import { debounce, formatBytes, formatDate } from './shared/js/utils.js';
```

`auth.js` and `api.js` export a ready instance as the default, and the classes `EosAuth` and `EosApiClient` for use with your own settings:

```js
import { EosAuth } from './shared/js/auth.js';

const auth = new EosAuth({ baseUrl: 'https://example.com/api' });
```

## Principle

> Write once, use everywhere. Bug fixes and improvements in `shared/` reach every platform that imports it.
