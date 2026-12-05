import type { AppEvent, Payment } from '../types/events';
import type { CategoryId } from '../components/productCategories';

export type Lang = 'tl' | 'en';

export const LANG_STORAGE_KEY = 'merkado.lang';

export function loadLang(): Lang {
  try {
    const raw = window.localStorage.getItem(LANG_STORAGE_KEY);
    if (raw === 'en' || raw === 'tl') return raw;
  } catch {
    // storage unavailable
  }
  return 'tl';
}

export function saveLang(lang: Lang): void {
  try {
    window.localStorage.setItem(LANG_STORAGE_KEY, lang);
  } catch {
    // storage unavailable
  }
}

export interface Messages {
  loading: string;
  cancel: string;
  save: string;
  showAll: string;
  noProducts: string;
  noMatchingProducts: string;
  noPrice: string;
  searchPlaceholder: string;
  searchLabel: string;
  clearSearch: string;
  nOfTotal: (shown: number, total: number) => string;
  notSaved: (msg: string) => string;
  tabs: {
    navLabel: string;
    benta: string;
    araw: string;
    stock: string;
    ngayon: string;
    settings: string;
    unsentAria: (n: number) => string;
  };
  categories: {
    groupLabel: string;
    labels: Record<CategoryId, string>;
  };
  payment: {
    groupLabel: string;
    labels: Record<Payment, string>;
  };
  login: {
    subtitle: string;
    email: string;
    password: string;
    showPassword: string;
    hidePassword: string;
    submit: string;
    submitting: string;
    error: (raw: string) => string;
  };
  benta: {
    title: string;
    clearAll: string;
    emptyPrefix: string;
    emptyMiddle: string;
    emptyRefresh: string;
    gridHelp: string;
    gridLabel: string;
    tileInCart: (qty: number) => string;
    cartLabel: string;
    cartEmpty: string;
    removeItem: (name: string) => string;
    decreaseItem: (name: string) => string;
    increaseItem: (name: string) => string;
    qtyEditAria: (name: string, qty: number) => string;
    checkoutLabel: string;
    zeroPieces: string;
    cartSummary: (units: number, lines: number) => string;
    choosePaymentHint: string;
    savedToast: string;
  };
  qtyDialog: {
    prompt: (unit: string) => string;
    help: string;
    set: string;
  };
  araw: {
    title: string;
    rainy: string;
    closed: string;
    loggedToday: string;
    tapToCancel: string;
    rainyToast: string;
    closedToast: string;
    stockoutTitle: string;
    stockoutHelp: string;
    loggedTag: string;
    undoBtn: string;
    undoStockoutAria: (name: string) => string;
    saveStockouts: (count: number) => string;
    stockoutToast: string;
    closedDialogTitle: string;
    closedDialogMessage: string;
    closedDialogConfirm: string;
    cancelDialogTitle: (label: string) => string;
    cancelDialogMessage: string;
    cancelDialogConfirm: string;
    canceledToast: string;
    canceledQueuedToast: string;
  };
  stock: {
    title: string;
    help: string;
    allBtn: string;
    countedBtn: (count: number) => string;
    saveCounts: (count: number) => string;
    savedToast: string;
  };
  ngayon: {
    title: string;
    summaryLabel: string;
    totalToday: string;
    piecesAndSales: (units: number, sales: number) => string;
    breakdownLabel: string;
    send: string;
    noneUnsent: string;
    nUnsent: (n: number) => string;
    lastSent: (ts: string) => string;
    offlineNotice: string;
    sendError: (msg: string) => string;
    rejectedTitle: (n: number) => string;
    reasonPrefix: string;
    noReason: string;
    deleteBtn: string;
    salesTitle: string;
    noSalesToday: string;
    voided: string;
    voidQueued: string;
    synced: string;
    unsent: string;
    voidBtn: string;
    voidAria: (time: string) => string;
    voidDialogTitle: string;
    voidDialogConfirm: string;
    voidRemovedToast: string;
    voidQueuedToast: string;
    voidFailed: (msg: string) => string;
    deleteDialogTitle: string;
    deleteDialogMessage: string;
    deleteDialogConfirm: string;
    eventLabels: Record<AppEvent['type'], string>;
    fallbackProduct: (id: number) => string;
  };
  syncBadge: {
    syncing: string;
    allSynced: string;
    nUnsent: (n: number) => string;
  };
  clock: {
    skew: (mins: number) => string;
    backwards: string;
  };
  settings: {
    title: string;
    languageTitle: string;
    languageHelp: string;
    deviceLabel: string;
    deviceHelp: string;
    deviceSavedToast: string;
    productsTitle: string;
    productsOnPhone: (n: number) => string;
    lastRefresh: (ts: string) => string;
    refreshBtn: string;
    refreshedToast: string;
    refreshFailed: (msg: string) => string;
    noSignal: string;
    accountTitle: string;
    logoutBtn: string;
    versionPrefix: string;
    logoutTitle: string;
    logoutUnsent: (n: number) => string;
    logoutMessage: string;
  };
  updatePrompt: {
    banner: string;
    dismiss: string;
  };
}

export const STRINGS: Record<Lang, Messages> = {
  tl: {
    loading: 'Naglo-load…',
    cancel: 'Huwag na',
    save: 'I-save',
    showAll: 'Ipakita lahat',
    noProducts: 'Wala pang produkto.',
    noMatchingProducts: 'Walang tugmang produkto.',
    noPrice: 'Walang presyo',
    searchPlaceholder: 'Maghanap ng produkto...',
    searchLabel: 'Maghanap ng produkto',
    clearSearch: 'Burahin ang hanap',
    nOfTotal: (shown, total) => `${shown} sa ${total} produkto`,
    notSaved: (msg) => `Hindi na-save: ${msg}`,
    tabs: {
      navLabel: 'Mga screen',
      benta: 'Benta',
      araw: 'Araw',
      stock: 'Stock',
      ngayon: 'Ngayon',
      settings: 'Settings',
      unsentAria: (n) => `${n} hindi pa naipadala`,
    },
    categories: {
      groupLabel: 'Kategorya ng produkto',
      labels: {
        all: 'Lahat',
        condiments: 'Sarsa & Toyo',
        pasta: 'Tomato & Pasta',
        canned: 'De-lata',
        dairy: 'Gatas & Keso',
        frozen: 'Frozen',
        baking_sweets: 'Baking & Matamis',
      },
    },
    payment: {
      groupLabel: 'Paraan ng bayad',
      labels: {
        Cash: 'Cash',
        GCash: 'GCash',
        Utang: 'Utang',
      },
    },
    login: {
      subtitle: 'Mag-login para makapagtala ng benta.',
      email: 'Email',
      password: 'Password',
      showPassword: 'Ipakita',
      hidePassword: 'Itago',
      submit: 'Mag-login',
      submitting: 'Naglo-login…',
      error: (raw) => {
        const e = raw.toLowerCase();
        if (e.includes('invalid login') || e.includes('invalid credentials')) return 'Mali ang email o password.';
        if (e.includes('email not confirmed')) return 'Hindi pa kumpirmado ang email. Tingnan ang inbox.';
        if (e.includes('fetch') || e.includes('network') || !navigator.onLine) {
          return 'Walang signal. Subukan ulit kapag may internet.';
        }
        if (e.includes('rate') || e.includes('too many')) {
          return 'Masyadong maraming subok. Maghintay ng ilang minuto.';
        }
        return `Hindi maka-login: ${raw}`;
      },
    },
    benta: {
      title: 'Benta',
      clearAll: 'Burahin lahat',
      emptyPrefix: 'Wala pang produkto. Buksan ang',
      emptyMiddle: 'at pindutin ang',
      emptyRefresh: 'I-refresh ang produkto',
      gridHelp: 'Pindutin para magdagdag ng isa. Pindutin nang matagal para mag-type ng dami.',
      gridLabel: 'Mga produkto',
      tileInCart: (qty) => `, ${qty} sa listahan`,
      cartLabel: 'Listahan ng benta',
      cartEmpty: 'Pindutin ang produkto para idagdag.',
      removeItem: (name) => `Alisin ang ${name}`,
      decreaseItem: (name) => `Bawasan ang ${name}`,
      increaseItem: (name) => `Dagdagan ang ${name}`,
      qtyEditAria: (name, qty) => `Dami ng ${name}: ${qty}. Pindutin para palitan.`,
      checkoutLabel: 'Bayad',
      zeroPieces: '0 piraso',
      cartSummary: (units, lines) => `${units} piraso · ${lines} uri`,
      choosePaymentHint: 'Piliin muna ang bayad.',
      savedToast: 'Naitala na!',
    },
    qtyDialog: {
      prompt: (unit) => `Ilan? (${unit})`,
      help: '0 para alisin sa listahan.',
      set: 'Itakda',
    },
    araw: {
      title: 'Araw',
      rainy: 'Umuulan ngayon',
      closed: 'Sarado ngayon',
      loggedToday: 'Naitala na ngayong araw',
      tapToCancel: 'Pindutin para bawiin',
      rainyToast: 'Naitala na: umuulan ngayon.',
      closedToast: 'Naitala na: sarado ngayon.',
      stockoutTitle: 'Ubos na',
      stockoutHelp: 'Markahan ang mga produktong naubos ngayon.',
      loggedTag: 'Naitala na',
      undoBtn: 'Bawiin',
      undoStockoutAria: (name) => `Bawiin ang ubos na para sa ${name}`,
      saveStockouts: (count) => (count > 0 ? `I-save ang ubos (${count})` : 'I-save ang ubos'),
      stockoutToast: 'Naitala na ang ubos!',
      closedDialogTitle: 'Sarado ang tindahan ngayon?',
      closedDialogMessage: 'Itatala na hindi bukas ang tindahan ngayong araw.',
      closedDialogConfirm: 'Oo, sarado',
      cancelDialogTitle: (label) => `Bawiin ang "${label}"?`,
      cancelDialogMessage: 'Aalisin ito sa tala ng araw ngayon.',
      cancelDialogConfirm: 'Oo, bawiin',
      canceledToast: 'Binawi na ang tala.',
      canceledQueuedToast: 'Babawiin pagka-padala.',
    },
    stock: {
      title: 'Stock',
      help: 'Ilagay kung ilan pa ang natitira sa bawat produkto. Puwedeng iwanang blangko ang hindi binilang.',
      allBtn: 'Lahat',
      countedBtn: (count) => `Binilang (${count})`,
      saveCounts: (count) => (count > 0 ? `I-save ang bilang (${count})` : 'I-save ang bilang'),
      savedToast: 'Naitala na ang bilang!',
    },
    ngayon: {
      title: 'Ngayon',
      summaryLabel: 'Kabuuan ngayong araw',
      totalToday: 'Kabuuan ngayon',
      piecesAndSales: (_units, sales) => `piraso · ${sales} benta`,
      breakdownLabel: 'Benta ayon sa bayad',
      send: 'Ipadala',
      noneUnsent: 'Walang naiwan.',
      nUnsent: (n) => `${n} hindi pa naipadala.`,
      lastSent: (ts) => ` Huling padala: ${ts}.`,
      offlineNotice: 'Walang signal. Ipapadala ito kapag may internet na.',
      sendError: (msg) => `Hindi naipadala: ${msg}`,
      rejectedTitle: (n) => `Hindi tinanggap ng server (${n})`,
      reasonPrefix: 'Dahilan:',
      noReason: 'walang dahilan',
      deleteBtn: 'Burahin',
      salesTitle: 'Mga benta ngayon',
      noSalesToday: 'Wala pang benta ngayong araw.',
      voided: 'Binawi na',
      voidQueued: 'Babawiin pagka-padala',
      synced: 'Naipadala',
      unsent: 'Hindi pa naipadala',
      voidBtn: 'Bawiin',
      voidAria: (time) => `Bawiin ang benta ng ${time}`,
      voidDialogTitle: 'Bawiin ang benta?',
      voidDialogConfirm: 'Oo, bawiin',
      voidRemovedToast: 'Binawi na ang benta.',
      voidQueuedToast: 'Babawiin pagka-padala.',
      voidFailed: (msg) => `Hindi nabawi: ${msg}`,
      deleteDialogTitle: 'Burahin ito?',
      deleteDialogMessage: 'Hindi na ito ipapadala. Gawin ulit kung kailangan pa.',
      deleteDialogConfirm: 'Oo, burahin',
      eventLabels: {
        sale: 'Benta',
        stockout: 'Ubos na',
        rainy: 'Umuulan',
        closed: 'Sarado',
        stock_count: 'Bilang ng stock',
        void: 'Bawiin',
        void_day_event: 'Bawiin ang tala ng araw',
      },
      fallbackProduct: (id) => `Produkto #${id}`,
    },
    syncBadge: {
      syncing: 'Ipinapadala…',
      allSynced: 'Naipadala lahat',
      nUnsent: (n) => `${n} hindi pa naipadala`,
    },
    clock: {
      skew: (mins) => `Mali ang oras ng telepono (${mins} min layo sa server). Ayusin ang oras.`,
      backwards: 'May bentang mas luma ang petsa kaysa sa nauna. Suriin ang oras.',
    },
    settings: {
      title: 'Settings',
      languageTitle: 'Wika / Language',
      languageHelp: 'Piliin kung Tagalog o English ang gamit sa app.',
      deviceLabel: 'Pangalan ng phone',
      deviceHelp: 'Letters, numbers, - at _ lang. Halimbawa: phone-1.',
      deviceSavedToast: 'Naitala na ang pangalan ng phone.',
      productsTitle: 'Produkto',
      productsOnPhone: (n) => `${n} produkto sa phone.`,
      lastRefresh: (ts) => ` Huling refresh: ${ts}.`,
      refreshBtn: 'I-refresh ang produkto',
      refreshedToast: 'Na-refresh na ang produkto.',
      refreshFailed: (msg) => `Hindi na-refresh: ${msg}`,
      noSignal: 'walang signal',
      accountTitle: 'Account',
      logoutBtn: 'Mag-logout',
      versionPrefix: 'MerkaDo Tindahan · bersyon',
      logoutTitle: 'Mag-logout?',
      logoutUnsent: (n) =>
        `May ${n} pang hindi naipadala. Mananatili ito sa phone at ipapadala pagka-login ulit.`,
      logoutMessage: 'Kailangang mag-login ulit para makapagtala.',
    },
    updatePrompt: {
      banner: 'May bagong bersyon, i-update',
      dismiss: 'Mamaya na',
    },
  },

  en: {
    loading: 'Loading…',
    cancel: 'Cancel',
    save: 'Save',
    showAll: 'Show all',
    noProducts: 'No products yet.',
    noMatchingProducts: 'No matching products.',
    noPrice: 'No price',
    searchPlaceholder: 'Search products...',
    searchLabel: 'Search products',
    clearSearch: 'Clear search',
    nOfTotal: (shown, total) => `${shown} of ${total} products`,
    notSaved: (msg) => `Could not save: ${msg}`,
    tabs: {
      navLabel: 'Screens',
      benta: 'Sales',
      araw: 'Day',
      stock: 'Stock',
      ngayon: 'Today',
      settings: 'Settings',
      unsentAria: (n) => `${n} unsent`,
    },
    categories: {
      groupLabel: 'Product categories',
      labels: {
        all: 'All',
        condiments: 'Condiments',
        pasta: 'Tomato & Pasta',
        canned: 'Canned Goods',
        dairy: 'Dairy & Cheese',
        frozen: 'Frozen',
        baking_sweets: 'Baking & Sweets',
      },
    },
    payment: {
      groupLabel: 'Payment method',
      labels: {
        Cash: 'Cash',
        GCash: 'GCash',
        Utang: 'Credit',
      },
    },
    login: {
      subtitle: 'Log in to start recording sales.',
      email: 'Email',
      password: 'Password',
      showPassword: 'Show',
      hidePassword: 'Hide',
      submit: 'Log in',
      submitting: 'Logging in…',
      error: (raw) => {
        const e = raw.toLowerCase();
        if (e.includes('invalid login') || e.includes('invalid credentials')) return 'Incorrect email or password.';
        if (e.includes('email not confirmed')) return 'Email not confirmed yet. Check your inbox.';
        if (e.includes('fetch') || e.includes('network') || !navigator.onLine) {
          return 'No internet connection. Try again when online.';
        }
        if (e.includes('rate') || e.includes('too many')) {
          return 'Too many attempts. Please wait a few minutes.';
        }
        return `Could not log in: ${raw}`;
      },
    },
    benta: {
      title: 'Sales',
      clearAll: 'Clear all',
      emptyPrefix: 'No products yet. Open',
      emptyMiddle: 'and tap',
      emptyRefresh: 'Refresh products',
      gridHelp: 'Tap to add one. Press and hold to enter a custom quantity.',
      gridLabel: 'Products',
      tileInCart: (qty) => `, ${qty} in cart`,
      cartLabel: 'Sale items',
      cartEmpty: 'Tap a product to add it.',
      removeItem: (name) => `Remove ${name}`,
      decreaseItem: (name) => `Decrease ${name}`,
      increaseItem: (name) => `Increase ${name}`,
      qtyEditAria: (name, qty) => `Quantity for ${name}: ${qty}. Tap to change.`,
      checkoutLabel: 'Checkout',
      zeroPieces: '0 pcs',
      cartSummary: (units, lines) => `${units} ${units === 1 ? 'pc' : 'pcs'} · ${lines} ${lines === 1 ? 'item' : 'items'}`,
      choosePaymentHint: 'Choose a payment method first.',
      savedToast: 'Sale saved!',
    },
    qtyDialog: {
      prompt: (unit) => `Quantity? (${unit})`,
      help: 'Enter 0 to remove from list.',
      set: 'Set',
    },
    araw: {
      title: 'Day',
      rainy: 'Rainy today',
      closed: 'Closed today',
      loggedToday: 'Logged today',
      tapToCancel: 'Tap to undo',
      rainyToast: 'Logged: rainy today.',
      closedToast: 'Logged: store closed today.',
      stockoutTitle: 'Out of Stock',
      stockoutHelp: 'Check off products that ran out today.',
      loggedTag: 'Logged',
      undoBtn: 'Undo',
      undoStockoutAria: (name) => `Undo out-of-stock for ${name}`,
      saveStockouts: (count) => (count > 0 ? `Save stockouts (${count})` : 'Save stockouts'),
      stockoutToast: 'Stockouts saved!',
      closedDialogTitle: 'Store closed today?',
      closedDialogMessage: 'This will record that the store was closed today.',
      closedDialogConfirm: 'Yes, closed',
      cancelDialogTitle: (label) => `Cancel "${label}"?`,
      cancelDialogMessage: "This will remove it from today's day log.",
      cancelDialogConfirm: 'Yes, cancel',
      canceledToast: 'Entry canceled.',
      canceledQueuedToast: 'Will cancel on next sync.',
    },
    stock: {
      title: 'Stock',
      help: 'Enter how many units remain for each product. Leave uncounted items blank.',
      allBtn: 'All',
      countedBtn: (count) => `Counted (${count})`,
      saveCounts: (count) => (count > 0 ? `Save counts (${count})` : 'Save counts'),
      savedToast: 'Stock counts saved!',
    },
    ngayon: {
      title: 'Today',
      summaryLabel: "Today's summary",
      totalToday: "Today's total",
      piecesAndSales: (units, sales) => `${units === 1 ? 'pc' : 'pcs'} · ${sales} ${sales === 1 ? 'sale' : 'sales'}`,
      breakdownLabel: 'Sales by payment method',
      send: 'Sync now',
      noneUnsent: 'All caught up.',
      nUnsent: (n) => `${n} pending sync.`,
      lastSent: (ts) => ` Last synced: ${ts}.`,
      offlineNotice: 'No signal. Pending items will sync once online.',
      sendError: (msg) => `Sync failed: ${msg}`,
      rejectedTitle: (n) => `Rejected by server (${n})`,
      reasonPrefix: 'Reason:',
      noReason: 'no reason given',
      deleteBtn: 'Delete',
      salesTitle: "Today's sales",
      noSalesToday: 'No sales recorded today.',
      voided: 'Voided',
      voidQueued: 'Will void on sync',
      synced: 'Synced',
      unsent: 'Pending sync',
      voidBtn: 'Void',
      voidAria: (time) => `Void sale at ${time}`,
      voidDialogTitle: 'Void this sale?',
      voidDialogConfirm: 'Yes, void',
      voidRemovedToast: 'Sale voided.',
      voidQueuedToast: 'Will void on next sync.',
      voidFailed: (msg) => `Could not void: ${msg}`,
      deleteDialogTitle: 'Delete this item?',
      deleteDialogMessage: 'This will not be sent. Re-enter it if still needed.',
      deleteDialogConfirm: 'Yes, delete',
      eventLabels: {
        sale: 'Sale',
        stockout: 'Stockout',
        rainy: 'Rainy',
        closed: 'Closed',
        stock_count: 'Stock count',
        void: 'Void',
        void_day_event: 'Cancel day entry',
      },
      fallbackProduct: (id) => `Product #${id}`,
    },
    syncBadge: {
      syncing: 'Syncing…',
      allSynced: 'All synced',
      nUnsent: (n) => `${n} unsent`,
    },
    clock: {
      skew: (mins) => `Phone clock is off by ${mins} min from the server. Please check your time settings.`,
      backwards: 'A newer sale has an earlier timestamp than a previous one. Please check your clock.',
    },
    settings: {
      title: 'Settings',
      languageTitle: 'Language / Wika',
      languageHelp: 'Switch the app between Tagalog and English.',
      deviceLabel: 'Device name',
      deviceHelp: 'Letters, numbers, - and _ only. Example: phone-1.',
      deviceSavedToast: 'Device name saved.',
      productsTitle: 'Products',
      productsOnPhone: (n) => `${n} products on this device.`,
      lastRefresh: (ts) => ` Last refreshed: ${ts}.`,
      refreshBtn: 'Refresh products',
      refreshedToast: 'Products refreshed.',
      refreshFailed: (msg) => `Refresh failed: ${msg}`,
      noSignal: 'no signal',
      accountTitle: 'Account',
      logoutBtn: 'Log out',
      versionPrefix: 'MerkaDo Tindahan · version',
      logoutTitle: 'Log out?',
      logoutUnsent: (n) =>
        `There are ${n} unsent items. They will stay on this device and sync next time you log in.`,
      logoutMessage: 'You will need to log in again to record sales.',
    },
    updatePrompt: {
      banner: 'New version available, update',
      dismiss: 'Later',
    },
  },
};
