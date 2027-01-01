// SPDX-License-Identifier: GPL-3.0-only
// Local response processing only. No persistent storage, network access or logging.
(function () {
  "use strict";
  function filter() {
    const raw = $response.body;
    if (typeof raw !== 'string' || raw.length > 4194304 ||
        ($response.status && Number($response.status) >= 300)) return;
    // Keep decimal representations of long identifiers across JSON.parse/stringify.
    const marker = '__plus_i64__';
    if (raw.includes(marker) || /\\u005[fF]/.test(raw)) return;
    const safe = raw.replace(/"(?:[^"\\]|\\.)*"|-?\d+(?:\.\d+)?(?:[Ee][+-]?\d+)?/g,
      x => /^-?\d{16,}$/.test(x) ? '"' + marker + x + '"' : x);
    const obj = JSON.parse(safe);
    if (!obj || Array.isArray(obj) || typeof obj !== 'object' ||
        obj.success === false || obj.error || obj.error_code ||
        [obj.code, obj.errno, obj.status_code, obj.base_resp?.ret].some(x => x != null && Number(x) !== 0)) return;
    const data = obj.data;
    const [kind, live, shop, hot] = String($argument).split('|');
    let changed = false;
    function remove(parent, key, predicate) {
      if (!Array.isArray(parent?.[key])) return;
      const items = parent[key], filtered = items.filter(x => !x || typeof x !== 'object' || !predicate(x));
      if (items.length !== filtered.length) {
        changed = true;
        parent[key] = filtered;
      }
    }
    function drop(parent, key) {
      if (parent?.[key] != null) { delete parent[key]; changed = true; }
    }
    const present = v => v === true || v === 1 || v === '1' ||
      (v && typeof v === 'object' && Object.keys(v).length > 0);
    const ad = x => present(x?.is_ad) || present(x?.isAd) || present(x?.ad_info) ||
      present(x?.adInfo) || present(x?.ads_info) || present(x?.ad_data) ||
      [x?.type,x?.cell_type,x?.item_type,x?.model_type].some(t =>
        ['ad','advert','ad_card','ad_cell','advertisement','feed_advert','ad_inline'].includes(t));
    switch (kind) {
      case 'bili':
        remove(data, 'items', card => {
          if (card.card_goto === 'banner' && Array.isArray(card.banner_item)) {
            const n = card.banner_item.length;
            remove(card, 'banner_item', ad);
            return n > 0 && card.banner_item.length === 0;
          }
          return ad(card) || (/^cm_/.test(card.card_type) && /^ad(?:_|$)/.test(card.card_goto));
        });
        break;
      case 'xhs':
        const sponsored = x => ad(x) || (live === 'true' && x.model_type === 'live_v2') ||
          (shop === 'true' && (x.model_type === 'goods' ||
          (Array.isArray(x.note_attributes) && x.note_attributes.includes('goods'))));
        remove(obj,'data',sponsored);
        remove(data,'items',sponsored);
        break;
      case 'wx':
        if (Array.isArray(obj.advertisement_info) || obj.advertisement_num > 0) {
          obj.advertisement_info = [];
          obj.advertisement_num = 0;
          changed = true;
        }
        break;
      case 'weibo':
        const promo = x => ad(x) || x?.mblogtypename === '广告' || present(x?.promotion);
        const inSearch = /\/2\/searchall[?\/]/.test($request.url);
        const clean = x => {
          if (promo(x) || promo(x.data) || promo(x.mblog)) return true;
          if (inSearch && hot === 'true' && (x.itemid || x.data?.itemid || '').startsWith('c_type:51')) return true;
          for (const key of ['items','card_group']) remove(x,key,item => promo(item) || promo(item.data) ||
             (inSearch && hot === 'true' && (item.data?.itemid || item.itemid || '').startsWith('c_type:51')));
          return false;
        };
        for (const parent of [obj,data]) for (const key of ['statuses','items','cards']) remove(parent,key,clean);
        break;
      case 'zhihu':
        const zh = x => ad(x) || ad(x.origin_data) || ad(x.target) || present(x.adjson) ||
          x.common_card?.footline?.elements?.[0]?.text?.panel_text === '广告';
        remove(obj,'data',zh);
        remove(data,'data',zh);
        drop(obj,'ad_info');
        drop(data,'ad_info');
        break;
      case 'fq':
        for (const parent of [obj,data]) {
          for (const key of ['cell_list','items','feed_list','list','cards','item_list','book_list','data']) {
            remove(parent,key,ad);
          }
        }
        break;
      default: return;
    }
    if (changed) return {body:JSON.stringify(obj).replace(/"__plus_i64__(-?\d{16,})"/g,'$1')};
  }
  let out;
  try { out = filter(); } catch (_) {}
  $done(out || {});
})();
