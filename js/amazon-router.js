/**
 * Izaline Book Collection — Smart Amazon Marketplace Router + Persistent Store Switcher
 * - Auto-detects visitor marketplace via browser language + timezone (zero GeoIP / zero cookies)
 * - Fixes region-subtag precedence (fr-CA, es-MX, Catalan ca-ES, pt-PT vs pt-BR)
 * - Lets Denmark / expat readers override their Amazon Kindle store (persisted in localStorage)
 * - Supports Kindle links (`data-amazon-asin`), review links (`data-amazon-review-asin`),
 *   optional per-store affiliate tags, and UTM attribution forwarded to Umami analytics
 */
(function () {
  'use strict';

  var DEFAULT_ASIN = 'B0HRJF6DF4';
  var STORE_STORAGE_KEY = 'izaline_amazon_store_v1';
  var UTM_STORAGE_KEY = 'izaline_utm_v1';

  // Optional Amazon Associates tags per storefront (populate when enrolled)
  var AFFILIATE_TAGS = {};

  var STORES = [
    { domain: 'amazon.de', label: 'Amazon.de (DK / DE / EU)', shortLabel: 'Amazon.de' },
    { domain: 'amazon.com', label: 'Amazon.com (US / Global)', shortLabel: 'Amazon.com' },
    { domain: 'amazon.co.uk', label: 'Amazon.co.uk (UK / IE)', shortLabel: 'Amazon.co.uk' },
    { domain: 'amazon.se', label: 'Amazon.se (Sweden)', shortLabel: 'Amazon.se' },
    { domain: 'amazon.fr', label: 'Amazon.fr (France / BE)', shortLabel: 'Amazon.fr' },
    { domain: 'amazon.nl', label: 'Amazon.nl (Netherlands)', shortLabel: 'Amazon.nl' },
    { domain: 'amazon.es', label: 'Amazon.es (Spain / PT)', shortLabel: 'Amazon.es' },
    { domain: 'amazon.it', label: 'Amazon.it (Italy)', shortLabel: 'Amazon.it' },
    { domain: 'amazon.pl', label: 'Amazon.pl (Poland)', shortLabel: 'Amazon.pl' },
    { domain: 'amazon.ca', label: 'Amazon.ca (Canada)', shortLabel: 'Amazon.ca' },
    { domain: 'amazon.com.au', label: 'Amazon.com.au (AU / NZ)', shortLabel: 'Amazon.com.au' },
    { domain: 'amazon.co.jp', label: 'Amazon.co.jp (Japan)', shortLabel: 'Amazon.co.jp' },
    { domain: 'amazon.com.br', label: 'Amazon.com.br (Brazil)', shortLabel: 'Amazon.com.br' },
    { domain: 'amazon.com.mx', label: 'Amazon.com.mx (Mexico)', shortLabel: 'Amazon.com.mx' },
    { domain: 'amazon.in', label: 'Amazon.in (India)', shortLabel: 'Amazon.in' }
  ];

  function findStore(domain) {
    for (var i = 0; i < STORES.length; i++) {
      if (STORES[i].domain === domain) return STORES[i];
    }
    return null;
  }

  function detectDefaultMarketplace() {
    var lang = (navigator.language || navigator.userLanguage || '').toLowerCase();
    var tz = '';
    try {
      if (window.Intl && Intl.DateTimeFormat) {
        tz = Intl.DateTimeFormat().resolvedOptions().timeZone || '';
      }
    } catch (e) {}

    // 1. Explicit region subtags FIRST (prevents fr-CA -> .fr, es-MX -> .es, ca-ES -> .ca, pt-PT -> .br)
    if (/(?:^|-)ca$/.test(lang) && !/^ca(?:$|[-_])/.test(lang)) {
      return findStore('amazon.ca');
    }
    if (/-mx$/.test(lang)) return findStore('amazon.com.mx');
    if (/-br$/.test(lang)) return findStore('amazon.com.br');
    if (/-pt$/.test(lang)) return findStore('amazon.es');
    if (/-gb$/.test(lang) || /-ie$/.test(lang)) return findStore('amazon.co.uk');
    if (/-au$/.test(lang) || /-nz$/.test(lang)) return findStore('amazon.com.au');
    if (/-us$/.test(lang) && tz.indexOf('America/') === 0) return findStore('amazon.com');

    // 2. Timezone checks (high precision for location)
    if (
      tz.indexOf('Copenhagen') !== -1 ||
      tz.indexOf('Berlin') !== -1 ||
      tz.indexOf('Vienna') !== -1 ||
      tz.indexOf('Zurich') !== -1
    ) {
      return findStore('amazon.de');
    }
    if (tz.indexOf('Stockholm') !== -1) return findStore('amazon.se');
    if (tz.indexOf('London') !== -1 || tz.indexOf('Dublin') !== -1) return findStore('amazon.co.uk');
    if (tz.indexOf('Paris') !== -1 || tz.indexOf('Brussels') !== -1) return findStore('amazon.fr');
    if (tz.indexOf('Amsterdam') !== -1) return findStore('amazon.nl');
    if (tz.indexOf('Rome') !== -1) return findStore('amazon.it');
    if (tz.indexOf('Madrid') !== -1 || tz.indexOf('Lisbon') !== -1) return findStore('amazon.es');
    if (tz.indexOf('Warsaw') !== -1) return findStore('amazon.pl');
    if (
      tz.indexOf('Toronto') !== -1 ||
      tz.indexOf('Vancouver') !== -1 ||
      tz.indexOf('Montreal') !== -1 ||
      tz.indexOf('Edmonton') !== -1 ||
      tz.indexOf('Halifax') !== -1
    ) {
      return findStore('amazon.ca');
    }
    if (tz.indexOf('Sydney') !== -1 || tz.indexOf('Melbourne') !== -1 || tz.indexOf('Auckland') !== -1) {
      return findStore('amazon.com.au');
    }
    if (tz.indexOf('Tokyo') !== -1) return findStore('amazon.co.jp');
    if (tz.indexOf('Sao_Paulo') !== -1) return findStore('amazon.com.br');
    if (tz.indexOf('Mexico_City') !== -1) return findStore('amazon.com.mx');
    if (tz.indexOf('Calcutta') !== -1 || tz.indexOf('Kolkata') !== -1) return findStore('amazon.in');

    // 3. Language-prefix fallbacks
    if (lang.indexOf('da') === 0 || lang.indexOf('de') === 0) return findStore('amazon.de');
    if (lang.indexOf('sv') === 0) return findStore('amazon.se');
    if (lang.indexOf('fr') === 0) return findStore('amazon.fr');
    if (lang.indexOf('nl') === 0) return findStore('amazon.nl');
    if (lang.indexOf('it') === 0) return findStore('amazon.it');
    if (lang.indexOf('es') === 0 || lang === 'ca' || lang.indexOf('ca-') === 0) return findStore('amazon.es');
    if (lang.indexOf('pl') === 0) return findStore('amazon.pl');
    if (lang.indexOf('ja') === 0) return findStore('amazon.co.jp');
    if (lang.indexOf('pt') === 0) return findStore('amazon.com.br');

    return findStore('amazon.com');
  }

  function getSavedStoreDomain() {
    try {
      return localStorage.getItem(STORE_STORAGE_KEY) || '';
    } catch (e) {
      return '';
    }
  }

  function setSavedStoreDomain(domain) {
    try {
      if (domain) {
        localStorage.setItem(STORE_STORAGE_KEY, domain);
      } else {
        localStorage.removeItem(STORE_STORAGE_KEY);
      }
    } catch (e) {}
  }

  function resolveMarketplace() {
    var saved = findStore(getSavedStoreDomain());
    if (saved) return saved;
    return detectDefaultMarketplace();
  }

  function captureUtmAttribution() {
    try {
      var params = new URLSearchParams(window.location.search || '');
      var src = params.get('utm_source');
      var med = params.get('utm_medium');
      var cmp = params.get('utm_campaign');
      if (src || med || cmp) {
        sessionStorage.setItem(
          UTM_STORAGE_KEY,
          JSON.stringify({ source: src || '', medium: med || '', campaign: cmp || '' })
        );
      }
    } catch (e) {}
  }

  function readUtmAttribution() {
    try {
      var raw = sessionStorage.getItem(UTM_STORAGE_KEY);
      return raw ? JSON.parse(raw) : {};
    } catch (e) {
      return {};
    }
  }

  function buildProductUrl(domain, asin) {
    var url = 'https://www.' + domain + '/dp/' + encodeURIComponent(asin || DEFAULT_ASIN);
    var tag = AFFILIATE_TAGS[domain];
    if (tag) {
      url += '?tag=' + encodeURIComponent(tag);
    }
    return url;
  }

  function buildReviewUrl(domain, asin) {
    return 'https://www.' + domain + '/review/create-review?asin=' + encodeURIComponent(asin || DEFAULT_ASIN);
  }

  function applyMarketplaceToDom() {
    var market = resolveMarketplace();
    var utm = readUtmAttribution();

    var productLinks = document.querySelectorAll('[data-amazon-asin]');
    for (var i = 0; i < productLinks.length; i++) {
      var link = productLinks[i];
      var asin = link.getAttribute('data-amazon-asin') || DEFAULT_ASIN;
      link.href = buildProductUrl(market.domain, asin);
      link.title = 'Opens on ' + market.label;
      link.setAttribute('data-umami-event', 'amazon-click');
      link.setAttribute('data-umami-event-asin', asin);
      link.setAttribute('data-umami-event-store', market.domain);
      link.setAttribute('data-umami-event-page', window.location.pathname || '/');
      if (utm.source) link.setAttribute('data-umami-event-utm-source', utm.source);
      if (utm.medium) link.setAttribute('data-umami-event-utm-medium', utm.medium);
    }

    var reviewLinks = document.querySelectorAll('[data-amazon-review-asin]');
    for (var j = 0; j < reviewLinks.length; j++) {
      var rlink = reviewLinks[j];
      var rasin = rlink.getAttribute('data-amazon-review-asin') || DEFAULT_ASIN;
      rlink.href = buildReviewUrl(market.domain, rasin);
      rlink.title = 'Leave a review on ' + market.shortLabel;
      rlink.setAttribute('data-umami-event', 'amazon-review-click');
      rlink.setAttribute('data-umami-event-asin', rasin);
      rlink.setAttribute('data-umami-event-store', market.domain);
    }

    var storeLabels = document.querySelectorAll('[data-amazon-store-label]');
    for (var k = 0; k < storeLabels.length; k++) {
      storeLabels[k].textContent = market.shortLabel;
    }

    var selects = document.querySelectorAll('[data-amazon-store-select]');
    for (var s = 0; s < selects.length; s++) {
      if (selects[s].value !== market.domain) {
        selects[s].value = market.domain;
      }
    }
  }

  function initStoreSwitchers() {
    var market = resolveMarketplace();
    var selects = document.querySelectorAll('[data-amazon-store-select]');
    for (var i = 0; i < selects.length; i++) {
      var sel = selects[i];
      if (!sel.options.length) {
        for (var j = 0; j < STORES.length; j++) {
          var opt = document.createElement('option');
          opt.value = STORES[j].domain;
          opt.textContent = STORES[j].label;
          sel.appendChild(opt);
        }
      }
      sel.value = market.domain;
      sel.addEventListener('change', function (e) {
        var chosen = e.target.value;
        setSavedStoreDomain(chosen);
        applyMarketplaceToDom();
        if (window.umami && typeof window.umami.track === 'function') {
          window.umami.track('amazon-store-switch', { store: chosen, page: window.location.pathname || '/' });
        }
      });
    }
  }

  function init() {
    captureUtmAttribution();
    initStoreSwitchers();
    applyMarketplaceToDom();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

  window.IzalineAmazon = {
    STORES: STORES,
    resolveMarketplace: resolveMarketplace,
    setStore: function (domain) {
      if (!findStore(domain)) return false;
      setSavedStoreDomain(domain);
      applyMarketplaceToDom();
      return true;
    },
    getStoreUrl: function (asin) {
      return buildProductUrl(resolveMarketplace().domain, asin);
    },
    getReviewUrl: function (asin) {
      return buildReviewUrl(resolveMarketplace().domain, asin);
    }
  };
})();
