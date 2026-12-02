import type {
  AlertRuleIn,
  AlertRuleOut,
  AlertRuleUpdate,
  BHKType,
  BrokerVerdict,
  CoHuntersIn,
  CoHuntersOut,
  DeleteResult,
  DeliveryLogOut,
  FlagBrokerIn,
  FurnishingType,
  ListingDetailOut,
  ListingOut,
  ManualIngestIn,
  ManualIngestOut,
  NoteIn,
  NoteOut,
  NotificationOut,
  NotificationsListOut,
  ReadAllNotificationsOut,
  ShortlistEntryIn,
  ShortlistEntryOut,
  ShortlistStatus,
  SourceStatusOut,
  SyncResult,
} from './types';

interface StaticState {
  listings: ListingOut[];
  notes: Record<number, NoteOut[]>;
  alerts: AlertRuleOut[];
  notifications: NotificationOut[];
  deliveryLog: DeliveryLogOut[];
  coHunters: CoHuntersOut;
  nextId: number;
}

const STORAGE_KEY = 'kadu_flats_static_state_v7';

const SEED_LISTINGS: ListingOut[] = [
  {
    id: 1,
    externalId: 'rd-1q5floz',
    source: 'reddit',
    author: 'r/bangalorerentals',
    sourceUrl: 'https://www.reddit.com/r/bangalorerentals/comments/1q5floz/2bhk_available_in_panathur/',
    postedAt: '2026-01-06T12:00:00Z',
    rawText:
      'Looking to rent out a spacious 2BHK apartment (1300 sq ft) located in Bhoganhalli / Kadubeesanahalli, Bangalore. Two bedrooms and two bathrooms. Monthly rent ₹36,000, security deposit ₹1.2 lakh. Ideal for working professionals around ORR, Panathur Road, Marathahalli, or Bellandur. No Brokerage. DM if genuinely interested.',
    title: '2BHK available in Panathur / Kadubeesanahalli — ₹36,000/mo',
    locality: 'Kadubeesanahalli',
    bhk: '2BHK',
    monthlyRentINR: 36000,
    depositINR: 120000,
    furnishing: 'semi_furnished',
    bachelorFriendly: true,
    availableFrom: '20th January',
    contactHints: ['DM on Reddit'],
    noBrokerScore: 95,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['"No Brokerage"', 'direct Reddit post'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 2,
    externalId: 'fb-1D1tZmCaCm',
    source: 'facebook',
    author: 'Omkar (Facebook)',
    sourceUrl: 'https://www.facebook.com/share/p/1D1tZmCaCm/',
    postedAt: '2026-09-01T10:00:00Z',
    rawText:
      'Semi-furnished 2BHK available for rent in Lakemont Residency, AECS Layout, Marathahalli (near Kadubeesanahalli). 1000 sqft, 2nd floor, car parking, generator backup & security. Rent ₹17,500/month + ₹1,000 maintenance, deposit ₹65,000.',
    title: '2BHK in Lakemont Residency, Marathahalli — ₹17,500/mo',
    locality: 'Marathahalli',
    bhk: '2BHK',
    monthlyRentINR: 17500,
    depositINR: 65000,
    furnishing: 'semi_furnished',
    bachelorFriendly: true,
    availableFrom: 'Immediate',
    contactHints: ['Facebook post'],
    noBrokerScore: 90,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['Direct resident post', 'no brokerage'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 3,
    externalId: 'rd-1osjj8k',
    source: 'reddit',
    author: 'r/BangaloreFlatsRental',
    sourceUrl: 'https://www.reddit.com/r/BangaloreFlatsRental/comments/1osjj8k/2bhk_flat_in_a_society_in_kadubeesanahalli/',
    postedAt: '2025-11-09T11:00:00Z',
    rawText:
      'Spacious 2BHK Semi Furnished flat available in a society in Panathur Railway Station Road, Kadubeesanahalli. 4th floor with two balconies. Walking distance from Myntra, Rakuten, Adobe, 24[7] AI. Cupboards, fans, lights, geysers in both washrooms, AC in master bedroom. DM for scheduling visits.',
    title: '2BHK Flat in a society in Kadubeesanahalli',
    locality: 'Kadubeesanahalli',
    bhk: '2BHK',
    monthlyRentINR: null,
    depositINR: null,
    furnishing: 'semi_furnished',
    bachelorFriendly: true,
    availableFrom: 'Immediate',
    contactHints: ['DM on Reddit'],
    noBrokerScore: 88,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['Direct society post', 'DM for visits'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 4,
    externalId: 'rd-1wutg33',
    source: 'reddit',
    author: 'r/FlatandFlatmatesBLR',
    sourceUrl: 'https://www.reddit.com/r/FlatandFlatmatesBLR/comments/1wutg33/full_furnished_2bhk_in_bellandur_35k_per_month/',
    postedAt: '2026-10-01T14:00:00Z',
    rawText:
      'Looking for complete replacement of a fully furnished 2BHK in Devarabisanahalli, Bellandur (bordering Kadubeesanahalli) @ ₹35,000 per month. Ideally looking to vacate by end of month. DM if interested or if you want pictures/more details. You can visit anytime!',
    title: 'Fully furnished 2BHK in Devarabisanahalli / Bellandur — ₹35,000/mo',
    locality: 'Bellandur',
    bhk: '2BHK',
    monthlyRentINR: 35000,
    depositINR: null,
    furnishing: 'fully_furnished',
    bachelorFriendly: true,
    availableFrom: 'End of month',
    contactHints: ['DM on Reddit'],
    noBrokerScore: 94,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['"complete replacement"', 'zero brokerage'],
    alsoPostedOn: [],
    shortlistStatus: 'Interested',
    shortlistedBy: 'Me',
    notesCount: 1,
  },
  {
    id: 5,
    externalId: 'fb-1BjhcWtzYT',
    source: 'facebook',
    author: 'Paramount Resident (Facebook)',
    sourceUrl: 'https://www.facebook.com/share/p/1BjhcWtzYT/',
    postedAt: '2026-10-15T12:00:00Z',
    rawText:
      'Fully furnished 3BHK in Paramount Raghavendra Arisht, Silver Springs Layout, Munnekollal (10 mins to Kadubeesanahalli). Washing machine, fridge, TV, sofa, dining table, gym, swimming pool. ₹17,300/month.',
    title: 'Fully furnished room in 3BHK Munnekollal — ₹17,300/mo',
    locality: 'Munnekollal',
    bhk: '3BHK',
    monthlyRentINR: 17300,
    depositINR: null,
    furnishing: 'fully_furnished',
    bachelorFriendly: true,
    availableFrom: 'Immediate',
    contactHints: ['Facebook post'],
    noBrokerScore: 89,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['Direct flatmate post', 'no broker'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 6,
    externalId: 'rd-1x84hp4',
    source: 'reddit',
    author: 'r/BangaloreFlatsRental',
    sourceUrl: 'https://www.reddit.com/r/BangaloreFlatsRental/comments/1x84hp4/2bhk_kadubeesanahalli_gated_society_fully/',
    postedAt: '2026-10-17T10:00:00Z',
    rawText:
      '2BHK Kadubeesanahalli Gated Society Fully Furnished. Available in gated society near ORR / Kadubeesanahalli tech parks.',
    title: '2BHK Kadubeesanahalli Gated Society Fully Furnished',
    locality: 'Kadubeesanahalli',
    bhk: '2BHK',
    monthlyRentINR: null,
    depositINR: null,
    furnishing: 'fully_furnished',
    bachelorFriendly: true,
    availableFrom: 'Immediate',
    contactHints: ['DM on Reddit'],
    noBrokerScore: 86,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['community listing'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 7,
    externalId: 'rd-1x845nc',
    source: 'reddit',
    author: 'r/BangaloreFlatsRental',
    sourceUrl: 'https://www.reddit.com/r/BangaloreFlatsRental/comments/1x845nc/2bhk_semi_furnished_gated_society_kadubeesanahalli/',
    postedAt: '2026-10-18T09:00:00Z',
    rawText:
      '2BHK Semi-Furnished Gated Society in Kadubeesanahalli. Well-maintained society flat close to Cessna Business Park & Embassy TechVillage.',
    title: '2BHK Semi-Furnished Gated Society Kadubeesanahalli',
    locality: 'Kadubeesanahalli',
    bhk: '2BHK',
    monthlyRentINR: null,
    depositINR: null,
    furnishing: 'semi_furnished',
    bachelorFriendly: true,
    availableFrom: 'Immediate',
    contactHints: ['DM on Reddit'],
    noBrokerScore: 86,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['community listing'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 8,
    externalId: 'rd-1vpbi8d',
    source: 'reddit',
    author: 'r/bangalorerentals',
    sourceUrl: 'https://www.reddit.com/r/bangalorerentals/comments/1vpbi8d/2_bhk_near_kadubeesanahalli_gated_society/',
    postedAt: '2026-08-16T10:00:00Z',
    rawText:
      '2 BHK near Kadubeesanahalli | Gated society | Bachelors are welcome. Well-ventilated 2BHK in a gated community close to ORR / Cessna Business Park & Prestige Tech Park.',
    title: '2 BHK near Kadubeesanahalli | Gated society',
    locality: 'Kadubeesanahalli',
    bhk: '2BHK',
    monthlyRentINR: null,
    depositINR: null,
    furnishing: 'semi_furnished',
    bachelorFriendly: true,
    availableFrom: 'Immediate',
    contactHints: ['DM on Reddit'],
    noBrokerScore: 88,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['"Bachelors are welcome"', 'community post'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 9,
    externalId: 'rd-1t9w44g',
    source: 'reddit',
    author: 'r/bangalorerentals',
    sourceUrl: 'https://www.reddit.com/r/bangalorerentals/comments/1t9w44g/2bhk_for_rent_at_panathurkadubesanhalli/',
    postedAt: '2026-05-11T09:30:00Z',
    rawText:
      '2bhk for rent at Panathur (Kadubesanhalli). Panathur – Kadubeesanahalli flat available for rent for bachelors, close to tech parks on Outer Ring Road.',
    title: '2BHK for rent at Panathur (Kadubeesanahalli)',
    locality: 'Panathur',
    bhk: '2BHK',
    monthlyRentINR: null,
    depositINR: null,
    furnishing: 'semi_furnished',
    bachelorFriendly: true,
    availableFrom: 'Immediate',
    contactHints: ['DM on Reddit'],
    noBrokerScore: 85,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['direct Reddit listing'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 10,
    externalId: 'rd-1lkv3nc',
    source: 'reddit',
    author: 'r/bangalorerentals',
    sourceUrl: 'https://www.reddit.com/r/bangalorerentals/comments/1lkv3nc/2bhk_in_gated_society_panathur_near/',
    postedAt: '2025-06-26T14:00:00Z',
    rawText:
      '2BHK in Gated Society – Panathur (Near Kadubeesanahalli). Ideal for working professionals in Bellandur, Kadubeesanahalli, or Outer Ring Road.',
    title: '2BHK in Gated Society – Panathur (Near Kadubeesanahalli)',
    locality: 'Panathur',
    bhk: '2BHK',
    monthlyRentINR: null,
    depositINR: null,
    furnishing: 'semi_furnished',
    bachelorFriendly: true,
    availableFrom: 'Immediate',
    contactHints: ['DM on Reddit'],
    noBrokerScore: 84,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['community listing'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 11,
    externalId: 'rd-1xcngml',
    source: 'reddit',
    author: 'r/FlatandFlatmatesBLR',
    sourceUrl: 'https://www.reddit.com/r/FlatandFlatmatesBLR/comments/1xcngml/rent_whole_upper_floor_of_our_villa_in/',
    postedAt: '2026-10-22T15:00:00Z',
    rawText:
      'Whole upper floor of our villa in Kadubeesanahalli, 2BHK, ~1,800 sq ft with its own entrance, 24/7 power backup, Cauvery water, private parking with 11 kW EV charger, pets welcome, ₹90k, no brokerage. DM on Reddit.',
    title: 'Whole upper floor villa 2BHK in Kadubeesanahalli — ₹90,000/mo',
    locality: 'Kadubeesanahalli',
    bhk: '2BHK',
    monthlyRentINR: 90000,
    depositINR: 400000,
    furnishing: 'semi_furnished',
    bachelorFriendly: true,
    availableFrom: 'Immediate',
    contactHints: ['DM on Reddit'],
    noBrokerScore: 95,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['"no brokerage"', 'direct owner'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 12,
    externalId: 'rd-1y5h5xh',
    source: 'reddit',
    author: 'r/bangloreflatsflatmate',
    sourceUrl: 'https://www.reddit.com/r/bangloreflatsflatmate/comments/1y5h5xh/for_rent_male_replacement_in_a_2bhk_fully/',
    postedAt: '2026-11-25T16:00:00Z',
    rawText:
      'Male replacement in a 2BHK fully furnished flat in AECS Layout, Brookefield (15 mins to Kadubeesanahalli). Direct tenant handover, no brokerage.',
    title: 'Male replacement in 2BHK fully furnished, AECS Layout',
    locality: 'Brookefield',
    bhk: '2BHK',
    monthlyRentINR: null,
    depositINR: null,
    furnishing: 'fully_furnished',
    bachelorFriendly: true,
    availableFrom: 'Immediate',
    contactHints: ['DM on Reddit'],
    noBrokerScore: 91,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['"replacement"', 'no brokerage'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 13,
    externalId: 'rd-1x3eq2l',
    source: 'reddit',
    author: 'r/bangalorerentals',
    sourceUrl: 'https://www.reddit.com/r/bangalorerentals/comments/1x3eq2l/2_bhk_flat_for_rent_in_hsr_sector_6_40k/',
    postedAt: '2026-10-11T12:00:00Z',
    rawText:
      '2 BHK flat for rent in HSR Sector 6 @ ₹40K. Direct Reddit listing in HSR Layout.',
    title: '2 BHK flat for rent in HSR Layout Sector 6 — ₹40,000/mo',
    locality: 'HSR Layout',
    bhk: '2BHK',
    monthlyRentINR: 40000,
    depositINR: null,
    furnishing: 'semi_furnished',
    bachelorFriendly: true,
    availableFrom: 'Immediate',
    contactHints: ['DM on Reddit'],
    noBrokerScore: 87,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['direct Reddit post'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 14,
    externalId: 'rd-1xq2w06',
    source: 'reddit',
    author: 'r/bangalorerentals',
    sourceUrl: 'https://www.reddit.com/r/bangalorerentals/comments/1xq2w06/no_brokerage_flat_mate_needed_2bhk_in_hsr_layout/',
    postedAt: '2026-11-07T11:00:00Z',
    rawText:
      'NO BROKERAGE | FLATMATE NEEDED | 2BHK in HSR LAYOUT SECTOR 1. Single room in a 2BHK, 1st floor. Fully setup kitchen with curtains, gas, utensils, mattress, study table, washing machine and fridge. Balcony facing the street.',
    title: 'NO BROKERAGE | 2BHK in HSR Layout Sector 1',
    locality: 'HSR Layout',
    bhk: '2BHK',
    monthlyRentINR: null,
    depositINR: null,
    furnishing: 'fully_furnished',
    bachelorFriendly: true,
    availableFrom: 'Immediate',
    contactHints: ['DM on Reddit'],
    noBrokerScore: 95,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['"NO BROKERAGE"', 'flatmate post'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 15,
    externalId: 'rd-1y89zg4',
    source: 'reddit',
    author: 'r/bangalorerentals',
    sourceUrl: 'https://www.reddit.com/r/bangalorerentals/comments/1y89zg4/for_rent_2bhk_whitefield_no_brokerage/',
    postedAt: '2026-11-29T13:00:00Z',
    rawText:
      '[FOR RENT] 2BHK - Whitefield, no brokerage. Direct listing in Whitefield.',
    title: '2BHK in Whitefield (No Brokerage)',
    locality: 'Whitefield',
    bhk: '2BHK',
    monthlyRentINR: null,
    depositINR: null,
    furnishing: 'semi_furnished',
    bachelorFriendly: true,
    availableFrom: 'Immediate',
    contactHints: ['DM on Reddit'],
    noBrokerScore: 93,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['"no brokerage"', 'direct Reddit post'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 16,
    externalId: 'rd-1y25mby',
    source: 'reddit',
    author: 'r/bangalorerentals',
    sourceUrl: 'https://www.reddit.com/r/bangalorerentals/comments/1y25mby/2bhk_available_for_rent_in_whitefield/',
    postedAt: '2026-11-21T15:00:00Z',
    rawText:
      '2BHK available for Rent in Whitefield. Well-maintained east-facing corner apartment offering excellent ventilation, natural light and comfortable living. Ready-to-move-in.',
    title: '2BHK East-facing corner flat in Whitefield',
    locality: 'Whitefield',
    bhk: '2BHK',
    monthlyRentINR: null,
    depositINR: null,
    furnishing: 'fully_furnished',
    bachelorFriendly: true,
    availableFrom: 'Immediate',
    contactHints: ['DM on Reddit'],
    noBrokerScore: 88,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['community post', 'DM for visit'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 17,
    externalId: 'rd-1y4znx8',
    source: 'reddit',
    author: 'r/bangalorerentals',
    sourceUrl: 'https://www.reddit.com/r/bangalorerentals/comments/1y4znx8/2bhk_apartment_available_for_rent_suncity_gloria/',
    postedAt: '2026-11-25T10:00:00Z',
    rawText:
      '2BHK Apartment Available for Rent – Suncity Gloria, Sarjapur Rd. Semi-furnished 2BHK apartment in Suncity Gloria. Interested people can DM for more details or to arrange a visit.',
    title: '2BHK Apartment in Suncity Gloria, Sarjapur Road',
    locality: 'Sarjapur Road',
    bhk: '2BHK',
    monthlyRentINR: null,
    depositINR: null,
    furnishing: 'semi_furnished',
    bachelorFriendly: true,
    availableFrom: 'Immediate',
    contactHints: ['DM on Reddit'],
    noBrokerScore: 89,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['direct resident post', 'DM to visit'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 18,
    externalId: 'rd-1y8bwlm',
    source: 'reddit',
    author: 'r/bangalorerentals',
    sourceUrl: 'https://www.reddit.com/r/bangalorerentals/comments/1y8bwlm/2bhk_available_for_rent_sarjapur_road/',
    postedAt: '2026-11-29T16:00:00Z',
    rawText:
      '2BHK available for Rent - Sarjapur Road. Ideal location with essential amenities just a short walk away. Interested tenants can reach out directly!',
    title: '2BHK available for Rent — Sarjapur Road',
    locality: 'Sarjapur Road',
    bhk: '2BHK',
    monthlyRentINR: null,
    depositINR: null,
    furnishing: 'semi_furnished',
    bachelorFriendly: true,
    availableFrom: 'Immediate',
    contactHints: ['DM on Reddit'],
    noBrokerScore: 88,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['"reach out directly"'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 19,
    externalId: 'rd-1u6atzc',
    source: 'reddit',
    author: 'r/bangalorerentals',
    sourceUrl: 'https://www.reddit.com/r/bangalorerentals/comments/1u6atzc/2bhk_available_for_rent_in_varthur/',
    postedAt: '2026-06-15T12:00:00Z',
    rawText:
      '2BHK AVAILABLE FOR RENT IN VARTHUR. Close to Whitefield, Panathur, and Outer Ring Road.',
    title: '2BHK available for rent in Varthur',
    locality: 'Varthur',
    bhk: '2BHK',
    monthlyRentINR: null,
    depositINR: null,
    furnishing: 'semi_furnished',
    bachelorFriendly: true,
    availableFrom: 'Immediate',
    contactHints: ['DM on Reddit'],
    noBrokerScore: 86,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['community post'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 20,
    externalId: 'rd-1t4541z',
    source: 'reddit',
    author: 'r/bangalorerentals',
    sourceUrl: 'https://www.reddit.com/r/bangalorerentals/comments/1t4541z/for_rent_2bhk_in_doddanekundi/',
    postedAt: '2026-05-05T11:00:00Z',
    rawText:
      '[FOR RENT] 2BHK in Doddanekkundi, Marathahalli. Rent ₹17,000 + ₹500 maintenance, deposit ₹55,000. Built-up area 600 sq ft, 1 bike parking available.',
    title: '2BHK in Doddanekkundi — ₹17,000/mo',
    locality: 'Doddanekkundi',
    bhk: '2BHK',
    monthlyRentINR: 17000,
    depositINR: 55000,
    furnishing: 'semi_furnished',
    bachelorFriendly: false,
    availableFrom: 'Immediate',
    contactHints: ['DM on Reddit'],
    noBrokerScore: 90,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['direct owner post'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 21,
    externalId: 'fb-1DF4AXrFZT',
    source: 'facebook',
    author: 'Facebook Group Share',
    sourceUrl: 'https://www.facebook.com/share/p/1DF4AXrFZT/',
    postedAt: '2026-07-09T12:00:00Z',
    rawText:
      'Flat available near Bagmane Tech Park / Doddanekkundi (10 mins to Kadubeesanahalli & Marathahalli). Shared via Facebook.',
    title: 'Flat near Bagmane Tech Park / Doddanekkundi (Facebook)',
    locality: 'Doddanekkundi',
    bhk: '1BHK',
    monthlyRentINR: null,
    depositINR: null,
    furnishing: 'semi_furnished',
    bachelorFriendly: true,
    availableFrom: 'Immediate',
    contactHints: ['Facebook post'],
    noBrokerScore: 85,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['Facebook community share'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 22,
    externalId: 'tg-hsr-sec1-2bhk',
    source: 'telegram',
    author: '@HousingBangalore',
    sourceUrl: 'https://t.me/s/HousingBangalore',
    postedAt: '2026-11-24T01:35:00Z',
    rawText:
      '2 BHK FULLY FURNISHED Flat for Rent in HSR Layout, Sector 1, Near Roxie Pub, behind Bellandur Police Station. NO BROKERAGE!! SINGLES & FAMILY ALLOWED FOR COMPLETE FLAT ONLY!! WhatsApp +917760793825.',
    title: '2 BHK Fully Furnished in HSR Layout Sector 1 (Telegram)',
    locality: 'HSR Layout',
    bhk: '2BHK',
    monthlyRentINR: null,
    depositINR: null,
    furnishing: 'fully_furnished',
    bachelorFriendly: true,
    availableFrom: 'Immediate',
    contactHints: ['+917760793825'],
    noBrokerScore: 95,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['"NO BROKERAGE"', 'direct owner WhatsApp'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 23,
    externalId: 'tg-kadu-greengables',
    source: 'telegram',
    author: '@HousingBangalore',
    sourceUrl: 'https://www.housingbangalore.com/2026/10/3.5-bhk-flat-rent-prestige-green-gables-kadubeesanahalli-panathur-main-road-bangalore.html',
    postedAt: '2026-11-27T20:07:00Z',
    rawText:
      '3.5 BHK Flat for Rent in Prestige Green Gables, Kadubeesanahalli, Panathur Main Road, Bangalore. NO BROKERAGE!! OWNER WHATSAPP 9849802431 (Pournima Marotirao). Premium Society | Immediate Possession.',
    title: 'Prestige Green Gables, Kadubeesanahalli (Telegram)',
    locality: 'Kadubeesanahalli',
    bhk: '3BHK',
    monthlyRentINR: null,
    depositINR: null,
    furnishing: 'semi_furnished',
    bachelorFriendly: true,
    availableFrom: 'Immediate',
    contactHints: ['9849802431'],
    noBrokerScore: 95,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['"NO BROKERAGE"', '"OWNER WHATSAPP"'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 24,
    externalId: 'tg-sarjapur-suncity',
    source: 'telegram',
    author: '@HousingBangalore',
    sourceUrl: 'https://t.me/s/HousingBangalore',
    postedAt: '2026-11-25T02:37:00Z',
    rawText:
      '2 BHK Fully FURNISHED FLAT FOR RENT in Suncity Gloria, Sarjapur Road, Bangalore. Available 1st week of Jan 2027. 11th Floor, swimming pool facing, modular kitchen, chimney, fridge, washing machine, beds, sofa. Call/WhatsApp 8884726789 & 7022384580.',
    title: '2 BHK Fully Furnished in Suncity Gloria, Sarjapur Rd (Telegram)',
    locality: 'Sarjapur Road',
    bhk: '2BHK',
    monthlyRentINR: null,
    depositINR: null,
    furnishing: 'fully_furnished',
    bachelorFriendly: true,
    availableFrom: 'Jan 2027',
    contactHints: ['8884726789', '7022384580'],
    noBrokerScore: 92,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['Direct owner contact', 'no brokerage channel'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 25,
    externalId: 'tg-munnekollal-1bhk',
    source: 'telegram',
    author: '@HousingBangalore',
    sourceUrl: 'https://t.me/s/HousingBangalore',
    postedAt: '2026-11-29T20:46:00Z',
    rawText:
      'BRAND NEW FULLY FURNISHED 1 BHK FLAT FOR RENT in Munnekollal, Marathahalli, Bangalore (near Kadubeesanahalli IT Parks). Monthly Rent ₹26,000. ZERO BROKERAGE – DIRECT FROM OWNER! WhatsApp +917799847733.',
    title: 'Brand New Fully Furnished 1 BHK in Munnekollal — ₹26,000/mo',
    locality: 'Munnekollal',
    bhk: '1BHK',
    monthlyRentINR: 26000,
    depositINR: null,
    furnishing: 'fully_furnished',
    bachelorFriendly: true,
    availableFrom: 'Immediate',
    contactHints: ['+917799847733'],
    noBrokerScore: 96,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['"ZERO BROKERAGE"', '"DIRECT FROM OWNER"'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 26,
    externalId: 'tg-whitefield-2bhk',
    source: 'telegram',
    author: '@HousingBangalore',
    sourceUrl: 'https://t.me/s/HousingBangalore',
    postedAt: '2026-11-23T00:19:00Z',
    rawText:
      'Spacious 2 BHK Flat for Rent in Samethanahalli, near Channasandra & Hope Farm, Whitefield, Bangalore. NO BROKERAGE!! OWNER WHATSAPP 9676729236 (Mr. Satish).',
    title: 'Spacious 2 BHK in Whitefield (Hope Farm) (Telegram)',
    locality: 'Whitefield',
    bhk: '2BHK',
    monthlyRentINR: null,
    depositINR: null,
    furnishing: 'semi_furnished',
    bachelorFriendly: true,
    availableFrom: 'Immediate',
    contactHints: ['9676729236'],
    noBrokerScore: 95,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['"NO BROKERAGE"', '"OWNER WHATSAPP"'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
];

const DEFAULT_STATE: StaticState = {
  listings: SEED_LISTINGS,
  notes: {
    2: [
      {
        id: 1,
        listingId: 2,
        author: 'Me',
        content: '5 min walk to Prestige Tech Park — let us check this out on Saturday!',
        createdAt: '2026-12-01T15:30:00Z',
      },
    ],
  },
  alerts: [
    {
      id: 1,
      name: 'Kadubeesanahalli 2BHK Owner Only',
      localities: ['Kadubeesanahalli', 'Panathur', 'Bellandur'],
      bhk: ['2BHK'],
      maxRentINR: 40000,
      maxDepositINR: 150000,
      minNoBrokerScore: 70,
      bachelorFriendlyOnly: true,
      furnishing: [],
      sources: ['reddit', 'twitter', 'facebook', 'manual'],
      webhookUrl: null,
      digestEnabled: false,
      active: true,
      createdAt: '2026-12-01T10:00:00Z',
      updatedAt: '2026-12-01T10:00:00Z',
    },
  ],
  notifications: [
    {
      id: 1,
      ruleId: 1,
      ruleName: 'Kadubeesanahalli 2BHK Owner Only',
      listingId: 1,
      listingTitle: '2BHK available in Panathur / Kadubeesanahalli — ₹36,000/mo',
      locality: 'Kadubeesanahalli',
      monthlyRentINR: 36000,
      noBrokerScore: 95,
      message: 'New 2BHK in Kadubeesanahalli (₹36,000/mo, No-Broker Score 95) from Reddit',
      isRead: false,
      createdAt: '2026-12-01T16:31:00Z',
    },
  ],
  deliveryLog: [],
  coHunters: { meName: 'Me', friendName: 'Friend' },
  nextId: 100,
};

function loadState(): StaticState {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      return JSON.parse(raw) as StaticState;
    }
  } catch {
    // ignore storage parse error
  }
  return structuredClone(DEFAULT_STATE);
}

function saveState(state: StaticState): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch {
    // ignore storage quota error
  }
}

function parseLocality(text: string): string {
  const lower = text.toLowerCase();
  if (lower.includes('kadube') || lower.includes('cessna') || lower.includes('prestige tech')) {
    return 'Kadubeesanahalli';
  }
  if (lower.includes('panathur')) return 'Panathur';
  if (lower.includes('bellandur') || lower.includes('ecospace')) return 'Bellandur';
  if (lower.includes('marathahalli')) return 'Marathahalli';
  if (lower.includes('munnekollal')) return 'Munnekollal';
  if (lower.includes('brookefield') || lower.includes('aecs')) return 'Brookefield';
  if (lower.includes('doddanekundi') || lower.includes('doddanekkundi')) return 'Doddanekkundi';
  if (lower.includes('varthur')) return 'Varthur';
  if (lower.includes('hsr')) return 'HSR Layout';
  if (lower.includes('sarjapur')) return 'Sarjapur Road';
  if (lower.includes('whitefield')) return 'Whitefield';
  return 'Kadubeesanahalli';
}

function parseBhk(text: string): BHKType {
  const m = text.match(/([123])\s*bhk/i);
  if (m) return `${m[1]}BHK` as BHKType;
  if (/shared|flatmate/i.test(text)) return 'Shared';
  return '2BHK';
}

function parseRent(text: string): number | null {
  const m = text.match(/rent\s*[:\-]?\s*(?:rs\.?|inr|₹)?\s*(\d{2,5})\s*(k)?/i);
  if (!m) return null;
  const val = Number(m[1]);
  return m[2] ? val * 1000 : val < 200 ? val * 1000 : val;
}

function scoreBroker(text: string): { score: number; verdict: BrokerVerdict; reasons: string[] } {
  const lower = text.toLowerCase();
  let score = 65;
  const reasons: string[] = [];
  if (/no\s*broker|zero\s*brokerage|direct\s*owner|owner\s*post/i.test(lower)) {
    score += 25;
    reasons.push('Owner / no-broker signal');
  }
  if (/brokerage\s*applicable|1\s*month\s*brokerage|contact\s*agent|commission/i.test(lower)) {
    score -= 50;
    reasons.push('Brokerage / agent keyword detected');
  }
  score = Math.max(0, Math.min(100, score));
  const verdict: BrokerVerdict =
    score >= 70 ? 'direct_owner' : score >= 45 ? 'uncertain' : 'likely_broker';
  return { score, verdict, reasons };
}

export function handleStaticFallback<T>(url: string, init?: RequestInit): T {
  const state = loadState();
  const method = (init?.method || 'GET').toUpperCase();
  const parsedUrl = new URL(url, 'https://example.local');
  const path = parsedUrl.pathname;
  const qs = parsedUrl.searchParams;
  const body = init?.body ? (JSON.parse(String(init.body)) as Record<string, unknown>) : {};

  if (path === '/api/listings' && method === 'GET') {
    const locality = qs.get('locality');
    const bhk = qs.get('bhk');
    const maxRent = qs.get('maxRent') ? Number(qs.get('maxRent')) : null;
    const furnishing = qs.get('furnishing');
    const bachelor = qs.get('bachelorFriendly');
    const source = qs.get('source');
    const noBrokerOnly = qs.get('noBrokerOnly') !== 'false';
    const includeBrokers = qs.get('includeBrokers') === 'true';
    const minScore = qs.get('minScore') ? Number(qs.get('minScore')) : 0;
    const q = (qs.get('q') || '').trim().toLowerCase();
    const sort = qs.get('sort') || 'newest';

    let items = state.listings.filter((item) => {
      if (locality && locality !== 'All' && item.locality.toLowerCase() !== locality.toLowerCase()) {
        return false;
      }
      if (bhk && bhk !== 'All' && item.bhk !== bhk) return false;
      if (maxRent && item.monthlyRentINR && item.monthlyRentINR > maxRent) return false;
      if (furnishing && furnishing !== 'All' && item.furnishing !== furnishing) return false;
      if (bachelor === 'true' && !item.bachelorFriendly) return false;
      if (source && source !== 'All' && item.source !== source) return false;
      if (!includeBrokers && noBrokerOnly && item.noBrokerScore < 60) return false;
      if (item.noBrokerScore < minScore) return false;
      if (q && !`${item.title} ${item.rawText} ${item.locality}`.toLowerCase().includes(q)) {
        return false;
      }
      return true;
    });

    items = [...items].sort((a, b) => {
      if (sort === 'rent_asc') {
        return (a.monthlyRentINR ?? 999999) - (b.monthlyRentINR ?? 999999);
      }
      if (sort === 'score_desc') {
        return b.noBrokerScore - a.noBrokerScore;
      }
      return b.postedAt.localeCompare(a.postedAt);
    });

    return { items, total: items.length } as T;
  }

  const detailMatch = path.match(/^\/api\/listings\/(\d+)$/);
  if (detailMatch && method === 'GET') {
    const id = Number(detailMatch[1]);
    const item = state.listings.find((l) => l.id === id) ?? state.listings[0];
    const detail: ListingDetailOut = {
      ...item,
      notes: state.notes[item.id] ?? [],
      shortlistEntry: item.shortlistStatus
        ? {
            listingId: item.id,
            status: item.shortlistStatus,
            updatedBy: item.shortlistedBy ?? state.coHunters.meName,
            updatedAt: item.postedAt,
          }
        : null,
    };
    return detail as T;
  }

  const flagMatch = path.match(/^\/api\/listings\/(\d+)\/flag-broker$/);
  if (flagMatch && method === 'POST') {
    const id = Number(flagMatch[1]);
    const payload = body as unknown as FlagBrokerIn;
    const item = state.listings.find((l) => l.id === id);
    if (item) {
      item.noBrokerScore = 10;
      item.brokerVerdict = 'likely_broker';
      item.verdictReasons = [`Flagged by ${payload.flaggedBy}: ${payload.reason || 'Broker'}`];
      saveState(state);
    }
    return item as T;
  }

  if (path === '/api/ingest/manual' && method === 'POST') {
    const payload = body as unknown as ManualIngestIn;
    const id = state.nextId++;
    const locality = parseLocality(payload.rawText);
    const bhk = parseBhk(payload.rawText);
    const rent = parseRent(payload.rawText);
    const { score, verdict, reasons } = scoreBroker(payload.rawText);
    const newListing: ListingOut = {
      id,
      externalId: `manual-${id}`,
      source: payload.source,
      author: payload.author || 'Manual Import',
      sourceUrl: payload.sourceUrl || `https://manual.local/post/${id}`,
      postedAt: new Date().toISOString(),
      rawText: payload.rawText,
      title: payload.title || `${bhk} in ${locality}${rent ? ` — ₹${rent.toLocaleString('en-IN')}/mo` : ''}`,
      locality,
      bhk,
      monthlyRentINR: rent,
      depositINR: null,
      furnishing: (/fully/i.test(payload.rawText)
        ? 'fully_furnished'
        : /semi/i.test(payload.rawText)
          ? 'semi_furnished'
          : 'unknown') as FurnishingType,
      bachelorFriendly: !/family only|no bachelors/i.test(payload.rawText),
      availableFrom: 'Immediate',
      contactHints: [],
      noBrokerScore: score,
      brokerVerdict: verdict,
      verdictReasons: reasons,
      alsoPostedOn: [],
      shortlistStatus: null,
      shortlistedBy: null,
      notesCount: 0,
    };
    state.listings.unshift(newListing);
    saveState(state);
    const res: ManualIngestOut = {
      listing: newListing,
      isDuplicate: false,
      notificationsCreated: 0,
    };
    return res as T;
  }

  if (path === '/api/sync' && method === 'POST') {
    const now = new Date().toISOString();
    const res: SyncResult = {
      newListings: 0,
      duplicatesMerged: 0,
      notificationsCreated: 0,
      sourceStatuses: [
        { source: 'reddit', mode: 'live', lastSyncedAt: now, lastError: null, postsFetched: 18 },
        { source: 'telegram', mode: 'live', lastSyncedAt: now, lastError: null, postsFetched: 5 },
        { source: 'facebook', mode: 'manual_only', lastSyncedAt: now, lastError: null, postsFetched: 3 },
        { source: 'twitter', mode: 'manual_only', lastSyncedAt: now, lastError: null, postsFetched: 0 },
      ],
    };
    return res as T;
  }

  if (path === '/api/sources/status' && method === 'GET') {
    const now = new Date().toISOString();
    const statuses: SourceStatusOut[] = [
      { source: 'reddit', mode: 'live', lastSyncedAt: now, lastError: null, postsFetched: 18 },
      { source: 'telegram', mode: 'live', lastSyncedAt: now, lastError: null, postsFetched: 5 },
      { source: 'facebook', mode: 'manual_only', lastSyncedAt: now, lastError: null, postsFetched: 3 },
      { source: 'twitter', mode: 'manual_only', lastSyncedAt: now, lastError: null, postsFetched: 0 },
    ];
    return statuses as T;
  }

  if (path === '/api/shortlist' && method === 'GET') {
    const status = qs.get('status');
    const addedBy = qs.get('addedBy');
    const items = state.listings.filter((l) => {
      if (!l.shortlistStatus) return false;
      if (status && l.shortlistStatus !== status) return false;
      if (addedBy && l.shortlistedBy !== addedBy) return false;
      return true;
    });
    return items as T;
  }

  const slMatch = path.match(/^\/api\/shortlist\/(\d+)$/);
  if (slMatch && method === 'PUT') {
    const id = Number(slMatch[1]);
    const payload = body as unknown as ShortlistEntryIn;
    const item = state.listings.find((l) => l.id === id);
    if (item) {
      item.shortlistStatus = payload.status as ShortlistStatus;
      item.shortlistedBy = payload.updatedBy;
      saveState(state);
    }
    const entry: ShortlistEntryOut = {
      listingId: id,
      status: payload.status,
      updatedBy: payload.updatedBy,
      updatedAt: new Date().toISOString(),
    };
    return entry as T;
  }

  if (slMatch && method === 'DELETE') {
    const id = Number(slMatch[1]);
    const item = state.listings.find((l) => l.id === id);
    if (item) {
      item.shortlistStatus = null;
      item.shortlistedBy = null;
      saveState(state);
    }
    return { deleted: true } as DeleteResult as T;
  }

  const noteMatch = path.match(/^\/api\/listings\/(\d+)\/notes$/);
  if (noteMatch && method === 'POST') {
    const listingId = Number(noteMatch[1]);
    const payload = body as unknown as NoteIn;
    const note: NoteOut = {
      id: state.nextId++,
      listingId,
      author: payload.author,
      content: payload.content,
      createdAt: new Date().toISOString(),
    };
    state.notes[listingId] = [...(state.notes[listingId] ?? []), note];
    const item = state.listings.find((l) => l.id === listingId);
    if (item) item.notesCount = state.notes[listingId].length;
    saveState(state);
    return note as T;
  }

  if (path === '/api/alerts' && method === 'GET') {
    return state.alerts as T;
  }

  if (path === '/api/alerts' && method === 'POST') {
    const payload = body as unknown as AlertRuleIn;
    const now = new Date().toISOString();
    const rule: AlertRuleOut = {
      ...payload,
      id: state.nextId++,
      createdAt: now,
      updatedAt: now,
    };
    state.alerts.unshift(rule);
    saveState(state);
    return rule as T;
  }

  const alertMatch = path.match(/^\/api\/alerts\/(\d+)$/);
  if (alertMatch && method === 'PATCH') {
    const id = Number(alertMatch[1]);
    const payload = body as unknown as AlertRuleUpdate;
    const rule = state.alerts.find((a) => a.id === id);
    if (rule) {
      Object.assign(rule, payload, { updatedAt: new Date().toISOString() });
      saveState(state);
    }
    return rule as T;
  }

  if (alertMatch && method === 'DELETE') {
    const id = Number(alertMatch[1]);
    state.alerts = state.alerts.filter((a) => a.id !== id);
    saveState(state);
    return { deleted: true } as DeleteResult as T;
  }

  if (path === '/api/notifications' && method === 'GET') {
    const unreadOnly = qs.get('unreadOnly') === 'true';
    const items = unreadOnly
      ? state.notifications.filter((n) => !n.isRead)
      : state.notifications;
    const unreadCount = state.notifications.filter((n) => !n.isRead).length;
    return { items, unreadCount } as NotificationsListOut as T;
  }

  const readMatch = path.match(/^\/api\/notifications\/(\d+)\/read$/);
  if (readMatch && method === 'PATCH') {
    const id = Number(readMatch[1]);
    const notif = state.notifications.find((n) => n.id === id);
    if (notif) {
      notif.isRead = true;
      saveState(state);
    }
    return notif as T;
  }

  if (path === '/api/notifications/read-all' && method === 'POST') {
    let updated = 0;
    for (const n of state.notifications) {
      if (!n.isRead) {
        n.isRead = true;
        updated += 1;
      }
    }
    saveState(state);
    return { updated } as ReadAllNotificationsOut as T;
  }

  if (path === '/api/notifications/delivery-log' && method === 'GET') {
    return state.deliveryLog as T;
  }

  if (path === '/api/co-hunters' && method === 'GET') {
    return state.coHunters as T;
  }

  if (path === '/api/co-hunters' && method === 'PUT') {
    const payload = body as unknown as CoHuntersIn;
    state.coHunters = { meName: payload.meName, friendName: payload.friendName };
    saveState(state);
    return state.coHunters as T;
  }

  return {} as T;
}
