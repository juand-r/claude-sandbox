// What a shop is, as far as one can see it through its window.  The number of a trade is its place in this list: it stands in the table of shop fronts that the pipeline packs, and the wall shader
// furnishes the room and the window by it.  The words behind each trade are the kinds of places in pipeline/objects_places.py; every kind that has a shop window belongs to exactly one trade
// (tests/trades.test.mjs).  All of this belongs to the layer of today (docs/ERAS.md).
export const TRADES = {
  empty: ['vacant'],                                               // to let: a bare room, paper on the glass
  restaurant: ['restaurant'],
  cafe: ['cafe'],
  pastry: ['pastry'],                                              // a glass counter with cakes
  bar: ['bar', 'pub'],
  fast_food: ['fast_food'],
  bakery: ['bakery'],
  grocery: ['supermarket', 'convenience', 'mall'],
  butcher: ['butcher'],
  greengrocer: ['greengrocer'],
  wine: ['wine'],
  tobacco: ['tobacco'],                                            // by law nobody may see into the shops of the state's tobacco licence: a covered window
  florist: ['florist'],
  clothes: ['clothes'],
  shoes: ['shoes'],
  jewelry: ['jewelry', 'pawnbroker'],
  books: ['books'],
  gifts: ['gift', 'other_shop'],
  antiques: ['antiques', 'arts_centre', 'museum'],
  optician: ['optician'],
  pharmacy: ['pharmacy', 'medical_supply'],
  drugstore: ['drugstore'],
  hairdresser: ['hairdresser'],
  electronics: ['electronics'],
  furniture: ['furniture'],
  hardware: ['hardware', 'car_service'],
  sports: ['sports'],
  pet: ['pet'],
  office: ['office', 'bank', 'post_office', 'travel', 'exchange', 'government', 'police', 'embassy', 'funeral', 'car'],
  lobby: ['hotel', 'hostel'],
  surgery: ['doctor', 'dentist', 'hospital'],
  classroom: ['school', 'kindergarten', 'university', 'library', 'social'],
  gym: ['gym'],
  laundry: ['laundry'],
  posters: ['theatre', 'cinema'],
  covered: ['lottery', 'escape'],                                  // betting, gambling and escape rooms: foil over the whole glass
  beauty: ['beauty'],                                              // nails, cosmetics, massage
  repair: ['repair'],                                              // cobblers who cut keys, menders of clothes
  paper: ['stationery'],                                           // paper, copies, small printers
  household: ['variety'],
  toys: ['toys'],
  bicycles: ['bicycle'],
  fabric: ['fabric'],                                              // cloth by the metre, wool, thread: a sewing machine, reels, folded cloth
  china: ['china'],                                                // porcelain and glass: plates, vases, candlesticks
  sweets: ['sweets'],                                              // chocolate and sweets to take home: boxes with ribbons, no tables
  coffee: ['coffee_tea'],                                          // coffee and tea to take home: cups and tins
  // from here on: rooms of single places (pipeline/places_own.json gives a front the name of one of these); a new one goes to the end
  kadar: [], kadar_hall: [],                                       // Kádár étkezde, Klauzál tér 9: the part with the door, the larger part beside it
};
export const TRADE = Object.fromEntries(Object.keys(TRADES).map((name, number) => [name, number]));
export const OWN = TRADE.kadar;                                    // from this number on: single places
