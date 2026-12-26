// Small line icons, drawn for this app.
const PATHS = {
  home: 'M4 11l8-7 8 7v8a1 1 0 0 1-1 1h-4v-6H9v6H5a1 1 0 0 1-1-1z', groups: 'M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM2.5 20c.4-3.6 3-5.5 6.5-5.5s6.1 1.9 6.5 5.5M16 4.5a3.3 3.3 0 0 1 0 6.2M18 14.8c2 .7 3.2 2.5 3.5 5.2',
  add: 'M12 5v14M5 12h14', budget: 'M4 17a8 8 0 1 1 16 0M12 17l4-5M8 20h8', insights: 'M5 20v-7M12 20V5M19 20v-11',
  settings: 'M4 7h9M17 7h3M15 4.5v5M4 17h3M11 17h9M9 14.5v5', back: 'M15 5l-7 7 7 7', camera: 'M4 8h3.5L9 5.5h6L16.5 8H20v11H4zM12 16.5a3.2 3.2 0 1 0 0-6.4 3.2 3.2 0 0 0 0 6.4z', calc: 'M6 3h12v18H6zM9 7h6M9 12h.01M12 12h.01M15 12h.01M9 16h.01M12 16h.01M15 16h.01',
  invite: 'M10 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM3 20c.4-3.6 3.3-5.5 7-5.5 1.6 0 3 .4 4.2 1M18 14v6M15 17h6', bill: 'M6 3h12v18l-3-2-3 2-3-2-3 2zM9 8h6M9 12h6',
  Food: 'M7 3v7a2 2 0 0 0 2 2v9M11 3v7a2 2 0 0 1-2 2M9 3v6M17 21v-7h-2.5V8c0-3 1-5 2.5-5z', Transport: 'M5 16V7a3 3 0 0 1 3-3h8a3 3 0 0 1 3 3v9zM5 11h14M8 16v3M16 16v3M8.5 13.5h.01M15.5 13.5h.01', Housing: 'M4 11l8-7 8 7v9H4zM10 20v-5h4v5', Utilities: 'M13 3L6 13h5l-1 8 7-10h-5z',
  Entertainment: 'M4 6h16v4a2 2 0 0 0 0 4v4H4v-4a2 2 0 0 0 0-4zM14 6v12', Healthcare: 'M12 20C5 15.5 3.5 12 3.5 9a4.3 4.3 0 0 1 8.5-1 4.3 4.3 0 0 1 8.5 1c0 3-1.5 6.5-8.5 11z', Education: 'M2.5 9.5L12 5l9.5 4.5L12 14zM6.5 11.5V16c3 2.5 8 2.5 11 0v-4.5', Shopping: 'M5 8h14l-1 12H6zM9 8V7a3 3 0 0 1 6 0v1',
  Insurance: 'M12 3l7.5 2.5V11c0 5-3 8.2-7.5 10-4.5-1.8-7.5-5-7.5-10V5.5z', Other: 'M6 12h.01M12 12h.01M18 12h.01',
};
export const icon = (name) => `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="${PATHS[name]}"/></svg>`;
/** The colored square in front of an expense. */
export const tile = (category) => `<span class="tile ${category.toLowerCase()}">${icon(category)}</span>`;
