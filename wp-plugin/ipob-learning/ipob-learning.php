<?php
/**
 * Plugin Name: IPO Bulletin Learning Path
 * Plugin URI: https://ipobulletin.com/learning
 * Description: Institutional investor education learning path with 6 interactive beginner lessons, quizzes, progress tracking, DPDP export/deletion, and official regulatory links.
 * Version: 1.0.0
 * Author: IPO Bulletin Team
 * License: GPL-2.0-or-later
 * Text Domain: ipob-learning
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

// -----------------------------------------------------------------------------
// FEATURE FLAG: Default to OFF (false) per Claude work order
// -----------------------------------------------------------------------------
if ( ! defined( 'IPOB_LEARNING_ENABLED' ) ) {
	define( 'IPOB_LEARNING_ENABLED', false );
}

define( 'IPOB_LEARNING_VERSION', '1.0.0' );

class IPOB_Learning_Path {

	private static $instance = null;

	public static function get_instance() {
		if ( null === self::$instance ) {
			self::$instance = new self();
		}
		return self::$instance;
	}

	public function __construct() {
		add_action( 'rest_api_init', array( $this, 'register_rest_routes' ) );
		add_shortcode( 'ipob_learning_path', array( $this, 'render_shortcode' ) );
	}

	/**
	 * Defines the 6 core beginner lessons, complete with quizzes and official links.
	 */
	public static function get_lessons_data() {
		return array(
			1 => array(
				'id' => 1,
				'slug' => 'what-is-an-ipo',
				'title' => 'What is an Initial Public Offering (IPO)?',
				'read_time_min' => 5,
				'summary' => 'Understand the transition of a private company to public ownership, the difference between Fresh Issue and Offer for Sale (OFS), and primary vs secondary markets.',
				'official_source' => array(
					'name' => 'SEBI Investor Education Portal',
					'url' => 'https://investor.sebi.gov.in/',
					'note' => 'Official statutory guidance by the Securities and Exchange Board of India.'
				),
				'content' => "An Initial Public Offering (IPO) is the process through which a privately held company raises capital from the general public by issuing new shares or offering existing shares on recognized stock exchanges (such as NSE and BSE).\n\n" .
					"Key Concepts to Understand:\n" .
					"1. Fresh Issue vs. Offer for Sale (OFS): In a Fresh Issue, new equity shares are created and the subscription capital flows directly into the company's balance sheet to fund expansion, working capital, or debt repayment. In an Offer for Sale (OFS), existing promoters or private equity investors sell their existing shareholding; the capital flows to those selling shareholders rather than the company.\n" .
					"2. Primary Market vs. Secondary Market: The IPO takes place in the Primary Market, where securities are created and sold for the first time directly between the issuer and public applicants. Once listed, shares trade in the Secondary Market between investors.\n" .
					"3. Demat Account & ASBA: Under SEBI guidelines, all retail IPO bids must be submitted electronically through Application Supported by Blocked Amount (ASBA) linked to your bank account and PAN-verified Demat account.",
				'quiz' => array(
					array(
						'id' => 'q1_1',
						'question' => 'Where does capital raised from a Fresh Issue go?',
						'options' => array('Directly to existing promoters', "Into the company's bank balance sheet", 'To stock exchange reserve fund', 'To SEBI investor pool'),
						'correct_index' => 1,
						'explanation' => "Fresh issue capital goes directly to the company's balance sheet to fund stated corporate objectives."
					),
					array(
						'id' => 'q1_2',
						'question' => 'Who receives the funds in an Offer for Sale (OFS)?',
						'options' => array('The company management', 'The selling shareholders/promoters', 'Reserve Bank of India', 'The Lead Managers'),
						'correct_index' => 1,
						'explanation' => 'In an OFS, proceeds go to the exiting or selling shareholders, not the company.'
					),
					array(
						'id' => 'q1_3',
						'question' => 'What mechanism ensures money remains in your bank account until allotment?',
						'options' => array('Direct wire transfer', 'ASBA (Application Supported by Blocked Amount)', 'Physical demand draft', 'Cash deposit'),
						'correct_index' => 1,
						'explanation' => 'ASBA blocks your bid funds in your bank account until allotment is finalized.'
					),
					array(
						'id' => 'q1_4',
						'question' => 'Where does IPO subscription take place?',
						'options' => array('Secondary market', 'Primary market', 'Over-the-counter bond floor', 'Commodity derivatives ring'),
						'correct_index' => 1,
						'explanation' => 'New capital formation happens in the Primary Market; post-listing trading is Secondary Market.'
					),
					array(
						'id' => 'q1_5',
						'question' => 'Can you bid in an Indian IPO without an active Demat account?',
						'options' => array('Yes, physical share certificates will be couriered', 'No, Demat account is mandatory under SEBI regulations', 'Yes, if bidding under ₹50,000', 'Yes, through post office savings'),
						'correct_index' => 1,
						'explanation' => 'All public issue shares in India are issued exclusively in dematerialized form.'
					)
				)
			),
			2 => array(
				'id' => 2,
				'slug' => 'price-band-and-lot-size',
				'title' => 'Price Band and Lot Size Mechanics',
				'read_time_min' => 6,
				'summary' => 'Master floor price vs cap price, statutory 20% maximum band spread, minimum lot calculation, and bidding at Cut-Off Price.',
				'official_source' => array(
					'name' => 'NSE India IPO Primer',
					'url' => 'https://www.nseindia.com/products-services/equity-ipo',
					'note' => 'National Stock Exchange of India official public issues handbook.'
				),
				'content' => "In book-built issues, companies specify a price band rather than a fixed price.\n\n" .
					"Key Rules:\n" .
					"1. Price Band Spread: Under SEBI ICDR Regulations, the cap price cannot exceed 120% of the floor price (a maximum 20% spread). For example, if the floor is ₹500, the cap cannot exceed ₹600.\n" .
					"2. Minimum Lot Size: Retail investors cannot buy individual shares during an IPO; shares must be applied for in pre-determined lots designed to keep the minimum application value around ₹14,000–₹15,000.\n" .
					"3. Cut-Off Price: Retail investors (bidding up to ₹2 Lakh) can choose the 'Cut-Off' option. Bidding at cut-off ensures that your application remains valid regardless of where the final issue price is determined within the band.",
				'quiz' => array(
					array(
						'id' => 'q2_1',
						'question' => 'What is the maximum allowed spread between Floor Price and Cap Price under SEBI rules?',
						'options' => array('10%', '20%', '30%', '50%'),
						'correct_index' => 1,
						'explanation' => 'SEBI ICDR regulations mandate that the cap price cannot exceed 120% of the floor price (20% maximum spread).'
					),
					array(
						'id' => 'q2_2',
						'question' => 'If a price band is ₹200 to ₹240 and lot size is 60 shares, what is the minimum application cost at cap price?',
						'options' => array('₹12,000', '₹14,400', '₹15,000', '₹20,000'),
						'correct_index' => 1,
						'explanation' => '60 shares × ₹240 cap price = ₹14,400.'
					),
					array(
						'id' => 'q2_3',
						'question' => 'Which investor category is legally permitted to bid at the "Cut-Off Price"?',
						'options' => array('Qualified Institutional Buyers (QIBs)', 'High Net-worth Individuals (HNIs / NIIs)', 'Retail Individual Investors (bids ≤ ₹2 Lakh)', 'Foreign Portfolio Investors (FPIs)'),
						'correct_index' => 2,
						'explanation' => 'Only Retail Individual Investors and eligible employees can select the Cut-Off Price option.'
					),
					array(
						'id' => 'q2_4',
						'question' => 'What happens if a retail investor bids below the final discovered issue price?',
						'options' => array('The bid is automatically accepted at a discount', 'The bid is rejected and blocked funds are unblocked', 'The investor must pay penalty charges', 'Shares are allotted on credit'),
						'correct_index' => 1,
						'explanation' => 'Bids below the discovered cut-off price are rejected; ASBA funds are released by the bank.'
					),
					array(
						'id' => 'q2_5',
						'question' => 'Can retail investors submit multiple bids at different price points within the band?',
						'options' => array('Yes, up to 3 bid revisions on a single ASBA application', 'No, only one price can ever be entered', 'Yes, by submitting 5 separate applications from different banks', 'Yes, but only through physical brokers'),
						'correct_index' => 0,
						'explanation' => 'An ASBA form allows up to 3 price/quantity options; the highest total value is blocked.'
					)
				)
			),
			3 => array(
				'id' => 3,
				'slug' => 'investor-categories-and-quotas',
				'title' => 'Investor Categories & Reservation Quotas',
				'read_time_min' => 6,
				'summary' => 'Understand the strict allocation quotas: Retail (RII, ≤₹2 Lakh), Non-Institutional (NII/HNI, sNII vs bNII), QIB institutional allocations, and employee limits.',
				'official_source' => array(
					'name' => 'SEBI ICDR Regulations 2018',
					'url' => 'https://www.sebi.gov.in/legal/regulations/sep-2018/securities-and-exchange-board-of-india-issue-of-capital-and-disclosure-requirements-regulations-2018_40328.html',
					'note' => 'Chapter II and VI of SEBI Issue of Capital and Disclosure Requirements.'
				),
				'content' => "SEBI divides public issue applicants into distinct statutory categories with dedicated reservation buckets:\n\n" .
					"1. Retail Individual Investors (RII): Individuals bidding for a total application value of up to ₹2,00,000. In profitable companies qualifying under Regulation 6(1), minimum 35% of the net issue is reserved for retail (10% if under Regulation 6(2)).\n" .
					"2. Non-Institutional Investors (NII / HNI): High net-worth individuals and corporate entities bidding above ₹2 Lakh. Subdivided into:\n" .
					"   - Small NII (sNII): Bids between ₹2 Lakh and ₹10 Lakh (one-third of NII quota).\n" .
					"   - Big NII (bNII): Bids above ₹10 Lakh (two-thirds of NII quota).\n" .
					"3. Qualified Institutional Buyers (QIB): Mutual funds, banks, FPIs, and insurers. Minimum 50% reservation under Reg 6(1), or 75% under Reg 6(2). Anchor investors can be allocated up to 60% of QIB quota.\n" .
					"4. Employee Reservation: Up to 5% of post-issue capital may be reserved for full-time employees, often with an allowed discount.",
				'quiz' => array(
					array(
						'id' => 'q3_1',
						'question' => 'What is the maximum investment limit for the Retail Individual Investor (RII) category?',
						'options' => array('₹1,00,000', '₹2,00,000', '₹5,00,000', '₹10,00,000'),
						'correct_index' => 1,
						'explanation' => 'Under SEBI regulations, retail investor applications cannot exceed ₹2,00,000 in aggregate value.'
					),
					array(
						'id' => 'q3_2',
						'question' => 'How is the Small NII (sNII) category defined?',
						'options' => array('Bids between ₹50,000 and ₹1 Lakh', 'Bids between ₹2 Lakh and ₹10 Lakh', 'Bids between ₹10 Lakh and ₹50 Lakh', 'Bids above ₹1 Crore'),
						'correct_index' => 1,
						'explanation' => 'sNII represents bids exceeding ₹2,00,000 and up to ₹10,00,000.'
					),
					array(
						'id' => 'q3_3',
						'question' => 'What is the statutory ceiling for employee quota reservations in an IPO?',
						'options' => array('Up to 2% of capital', 'Up to 5% of post-issue capital', 'Up to 10% of capital', 'Up to 25% of capital'),
						'correct_index' => 1,
						'explanation' => 'SEBI ICDR limits employee reservation to a maximum of 5% of the post-issue capital.'
					),
					array(
						'id' => 'q3_4',
						'question' => 'What percentage of the QIB quota can be allocated to Anchor Investors?',
						'options' => array('Up to 30%', 'Up to 50%', 'Up to 60%', 'Up to 80%'),
						'correct_index' => 2,
						'explanation' => 'Up to 60% of the QIB portion can be allocated to anchor investors on a discretionary basis.'
					),
					array(
						'id' => 'q3_5',
						'question' => 'What happens if a retail applicant submits two bids using the same PAN across different brokers?',
						'options' => array('Both bids receive double allotment chance', 'Both bids are rejected as technical duplicates', 'One bid is promoted to HNI', 'Bids are merged into one mega lot'),
						'correct_index' => 1,
						'explanation' => 'Registrars match applications by PAN; multiple applications under the same PAN are automatically invalidated.'
					)
				)
			),
			4 => array(
				'id' => 4,
				'slug' => 'the-allotment-process',
				'title' => 'The Allotment Process & Probability',
				'read_time_min' => 7,
				'summary' => 'How the Basis of Allotment is finalized by registrars, the computer lottery system in oversubscribed retail, and ASBA unblocking.',
				'official_source' => array(
					'name' => 'BSE Public Issues Allotment Guide',
					'url' => 'https://www.bseindia.com/publicissue.html',
					'note' => 'Official exchange clearing and basis of allotment documentation.'
				),
				'content' => "Once an IPO closes, the designated Registrar (such as Link Intime, KFintech, or Bigshare) performs electronic deduplication and calculates the final Basis of Allotment under exchange oversight.\n\n" .
					"Retail Allotment Mechanics:\n" .
					"1. Equal Treatment Rule: Every valid retail applicant is treated equally for the minimum lot, irrespective of how many lots they applied for.\n" .
					"2. Oversubscription Lottery: If the retail portion is oversubscribed (e.g., 5x retail subscription), it is mathematically impossible to allot shares to everyone. The registrar executes an automated randomized computer draw (lottery) under public observation. Winners receive exactly 1 minimum lot; others receive zero.\n" .
					"3. NII Proportionate Allotment: In the NII category, allotment is made proportionately, subject to minimum lot allocations.\n" .
					"4. Fund Unblocking: Once the basis of allotment is approved by the stock exchange, the sponsor bank sends unblock requests to banks, releasing blocked ASBA funds within 24 hours.",
				'quiz' => array(
					array(
						'id' => 'q4_1',
						'question' => 'In an oversubscribed retail category, what determines who receives allotment?',
						'options' => array('First-come first-served submission time', 'Randomized electronic computer lottery', 'Total net-worth of applicant', 'Broker discretionary choice'),
						'correct_index' => 1,
						'explanation' => 'SEBI mandates a computerized lottery draw ensuring equal opportunity for all valid retail applicants.'
					),
					array(
						'id' => 'q4_2',
						'question' => 'Does applying for 13 retail lots instead of 1 lot increase your allotment probability in a heavily oversubscribed IPO?',
						'options' => array('Yes, it increases your chances 13 times', 'No, the lottery selects unique PAN applicants for 1 minimum lot', 'Yes, but only on day 1 of bidding', 'Yes, if applied through net banking'),
						'correct_index' => 1,
						'explanation' => 'Under SEBI retail rules, each valid PAN is treated equally for 1 minimum lot; bidding for extra lots does not increase lottery odds.'
					),
					array(
						'id' => 'q4_3',
						'question' => 'Who officially audits and approves the Basis of Allotment before publishing?',
						'options' => array('The Designated Stock Exchange', 'The Company Chief Financial Officer', 'The Lead Underwriter only', 'The Reserve Bank of India'),
						'correct_index' => 0,
						'explanation' => 'The Basis of Allotment is reviewed and approved by the designated stock exchange (NSE or BSE).'
					),
					array(
						'id' => 'q4_4',
						'question' => 'How can you check your official allotment status on allotment day?',
						'options' => array('On unofficial Telegram channels', 'On the designated registrar portal using PAN or Application number', 'By calling the company helpline', 'By visiting the local branch'),
						'correct_index' => 1,
						'explanation' => 'Official registrars (Link Intime, KFintech, Bigshare) and BSE/NSE website offer PAN-based verification.'
					),
					array(
						'id' => 'q4_5',
						'question' => 'What happens to your ASBA bank balance if you are not allotted shares?',
						'options' => array('Funds are forfeited as application fees', 'Blocked funds are automatically unblocked by your bank', 'Funds are converted into bonds', 'Funds are held for the next IPO'),
						'correct_index' => 1,
						'explanation' => 'Bank ASBA blocks are released promptly upon registrar non-allotment notification.'
					)
				)
			),
			5 => array(
				'id' => 5,
				'slug' => 'listing-day-mechanics',
				'title' => 'Listing Day Mechanics & T+3 Timetable',
				'read_time_min' => 6,
				'summary' => 'Understanding the mandatory T+3 listing cycle, pre-open price discovery session (09:00-09:45 IST), and first-day circuit rules.',
				'official_source' => array(
					'name' => 'SEBI T+3 Circular (2023)',
					'url' => 'https://www.sebi.gov.in/legal/circulars/aug-2023/reduction-in-timeline-for-listing-of-shares-in-public-issue-from-existing-t-6-days-to-t-3-days_75109.html',
					'note' => 'SEBI circular reducing public issue listing timeline to T+3 working days.'
				),
				'content' => "Listing Day is the date on which newly allotted shares begin secondary market trading on NSE and BSE.\n\n" .
					"Key Rules & Mechanics:\n" .
					"1. T+3 Settlement Timeline: Under SEBI's August 2023 mandate, the timeline between issue closure (Day T) and exchange listing is strictly 3 working days (T+3).\n" .
					"   - T: Issue Closes (17:00 IST)\n" .
					"   - T+1: Finalization of basis of allotment and UPI unblock initiation\n" .
					"   - T+2: Credit of demat shares to allotted accounts\n" .
					"   - T+3: Listing and trading debut at 10:00 IST\n" .
					"2. Pre-Open Discovery Session (09:00 to 09:45 IST): Buyers and sellers enter orders to discover equilibrium price without trades executing. Normal trading commences at 10:00 IST.\n" .
					"3. First-Day Circuit Filters: On mainboard IPOs with issue size ≥ ₹250 Crore, there is no price band circuit limit during the pre-open session; regular circuit bands (e.g., 20%) apply once discovery concludes.",
				'quiz' => array(
					array(
						'id' => 'q5_1',
						'question' => 'Under current SEBI regulations, how many working days after issue close does an IPO list?',
						'options' => array('T+1 days', 'T+3 days', 'T+6 days', 'T+10 days'),
						'correct_index' => 1,
						'explanation' => 'SEBI mandated the T+3 timeline in August 2023, making listing mandatory on the 3rd working day.'
					),
					array(
						'id' => 'q5_2',
						'question' => 'During which window on listing morning is the equilibrium opening price discovered?',
						'options' => array('08:00 to 08:30 IST', '09:00 to 09:45 IST', '10:00 to 10:15 IST', '11:00 to 11:30 IST'),
						'correct_index' => 1,
						'explanation' => 'The special pre-open call auction session runs from 09:00 to 09:45 IST on listing day.'
					),
					array(
						'id' => 'q5_3',
						'question' => 'At what time does continuous trading commence on listing day in India?',
						'options' => array('09:15 IST', '09:45 IST', '10:00 IST', '11:00 IST'),
						'correct_index' => 2,
						'explanation' => 'Normal secondary market trading for newly listed IPOs begins at 10:00 IST following the pre-open session.'
					),
					array(
						'id' => 'q5_4',
						'question' => 'When are allotted shares credited to the successful applicant\'s Demat account?',
						'options' => array('One month after listing', 'By T+2 working day before listing', 'Only after selling them', 'On the date of issue opening'),
						'correct_index' => 1,
						'explanation' => 'Demat share credit is completed on T+2 day, prior to trading commencement on T+3.'
					),
					array(
						'id' => 'q5_5',
						'question' => 'What is the lock-in period for 50% of the anchor investor allocation?',
						'options' => array('Zero days', '30 days', '90 days', '1 year'),
						'correct_index' => 1,
						'explanation' => 'SEBI requires a 30-day lock-in for 50% of anchor shares, and a 90-day lock-in for the remaining 50%.'
					)
				)
			),
			6 => array(
				'id' => 6,
				'slug' => 'primary-market-risks-and-red-flags',
				'title' => 'Primary Market Risks & Red Flags',
				'read_time_min' => 7,
				'summary' => 'Evaluate DRHP risk factors, high Offer for Sale dilution, valuation forward multiples, SME liquidity risks, and unofficial GMP traps.',
				'official_source' => array(
					'name' => 'SEBI Investor Awareness on Primary Market Risks',
					'url' => 'https://investor.sebi.gov.in/investor-education.html',
					'note' => 'Statutory investor education on financial diligence and risk disclosure.'
				),
				'content' => "Investing in IPOs carries substantial financial risks. Every prospective investor must perform fundamental diligence before committing capital.\n\n" .
					"Key Red Flags to Examine in the DRHP:\n" .
					"1. High Offer for Sale (OFS) vs. Fresh Capital: When 80–100% of the issue is an OFS, zero expansion capital enters the company. Early investors are cashing out at peak valuations.\n" .
					"2. Outstanding Litigation & Contingent Liabilities: Section II of every DRHP lists legal disputes, tax assessments, and regulatory actions that could impact future profitability.\n" .
					"3. Rich Valuations vs. Listed Peers: Compare the issue's price-to-earnings (P/E) multiple and price-to-book (P/B) multiple against established listed peers in the same industry.\n" .
					"4. The Unofficial GMP Trap: Grey Market Premium (GMP) is unregulated, volatile, and prone to manipulation. Bidding solely on the basis of high GMP without studying fundamentals frequently leads to severe listing-day losses.\n" .
					"5. SME Segment Illiquidity: SME platform IPOs carry minimum ticket sizes of ₹1 Lakh+ and have substantially lower post-listing liquidity compared to mainboard equities.",
				'quiz' => array(
					array(
						'id' => 'q6_1',
						'question' => 'Where in the DRHP can an investor find mandatory disclosure of business vulnerabilities and lawsuits?',
						'options' => array('Cover page only', 'Risk Factors section', 'Underwriter contact info', 'Glossary of terms'),
						'correct_index' => 1,
						'explanation' => 'The Risk Factors section (Internal and External risks) outlines all statutory vulnerabilities.'
					),
					array(
						'id' => 'q6_2',
						'question' => 'Why is an IPO consisting entirely of an Offer for Sale (OFS) considered a potential yellow flag?',
						'options' => array('Because SEBI bans 100% OFS issues', 'Because no new capital enters the company to fund business growth', 'Because retail investors are barred from bidding', 'Because banks refuse ASBA for OFS'),
						'correct_index' => 1,
						'explanation' => 'An OFS only enriches exiting shareholders; the issuing company receives none of the proceeds.'
					),
					array(
						'id' => 'q6_3',
						'question' => 'Is Grey Market Premium (GMP) regulated, guaranteed, or published by SEBI?',
						'options' => array('Yes, SEBI certifies GMP daily', 'No, GMP is an unofficial, unregulated indication from private channels', 'Yes, BSE publishes GMP at 17:00 IST', 'Yes, through the Reserve Bank'),
						'correct_index' => 1,
						'explanation' => 'GMP is completely unofficial and unregulated. It is not endorsed by regulators or exchanges.'
					),
					array(
						'id' => 'q6_4',
						'question' => 'What is a primary risk specific to investing in SME platform IPOs?',
						'options' => array('Higher minimum trading lot value (e.g. ₹1 Lakh+) and lower post-listing liquidity', 'Guaranteed loss of entire principal', 'No company accounts filed', 'Immediate mandatory delisting'),
						'correct_index' => 0,
						'explanation' => 'SME stocks must be traded in large lot increments, which can restrict liquidity during market downturns.'
					),
					array(
						'id' => 'q6_5',
						'question' => 'What should an investor compare to determine if an IPO is priced reasonably?',
						'options' => array('Only the total issue size in crores', 'The company\'s P/E, P/B, and ROE against established listed industry peers', 'The logo design and office location', 'The number of YouTube influencer recommendations'),
						'correct_index' => 1,
						'explanation' => 'Valuation multiples (P/E, P/B, EV/EBITDA) compared to listed industry peers provide objective pricing context.'
					)
				)
			)
		);
	}

	/**
	 * Register REST API routes.
	 */
	public function register_rest_routes() {
		register_rest_route( 'ipob-learning/v1', '/lessons', array(
			'methods' => 'GET',
			'callback' => array( $this, 'rest_get_lessons' ),
			'permission_callback' => '__return_true',
		) );

		register_rest_route( 'ipob-learning/v1', '/lesson/(?P<id>\d+)', array(
			'methods' => 'GET',
			'callback' => array( $this, 'rest_get_lesson_single' ),
			'permission_callback' => '__return_true',
		) );

		register_rest_route( 'ipob-learning/v1', '/quiz/submit', array(
			'methods' => 'POST',
			'callback' => array( $this, 'rest_submit_quiz' ),
			'permission_callback' => array( $this, 'rest_auth_check' ),
		) );

		register_rest_route( 'ipob-learning/v1', '/progress', array(
			'methods' => 'GET',
			'callback' => array( $this, 'rest_get_progress' ),
			'permission_callback' => array( $this, 'rest_auth_check' ),
		) );

		register_rest_route( 'ipob-learning/v1', '/data/export', array(
			'methods' => 'POST',
			'callback' => array( $this, 'rest_export_data' ),
			'permission_callback' => array( $this, 'rest_auth_check' ),
		) );

		register_rest_route( 'ipob-learning/v1', '/data/delete', array(
			'methods' => 'POST',
			'callback' => array( $this, 'rest_delete_data' ),
			'permission_callback' => array( $this, 'rest_auth_check' ),
		) );
	}

	public function rest_auth_check( $request ) {
		// Allows logged-in users or local tests passing user_id
		if ( is_user_logged_in() ) {
			return true;
		}
		$param_uid = $request->get_param( 'user_id' );
		if ( ! empty( $param_uid ) && ( defined( 'WP_ENVIRONMENT_TYPE' ) && 'production' !== WP_ENVIRONMENT_TYPE || defined( 'IPOB_TEST_MODE' ) ) ) {
			return true;
		}
		return new WP_Error( 'rest_forbidden', 'Authentication required for member progress data.', array( 'status' => 401 ) );
	}

	public function rest_get_lessons() {
		$lessons = self::get_lessons_data();
		$list = array();
		foreach ( $lessons as $l ) {
			$list[] = array(
				'id' => $l['id'],
				'slug' => $l['slug'],
				'title' => $l['title'],
				'read_time_min' => $l['read_time_min'],
				'summary' => $l['summary'],
				'official_source' => $l['official_source'],
				'quiz_question_count' => count( $l['quiz'] ),
			);
		}
		return rest_ensure_response( array(
			'success' => true,
			'enabled' => IPOB_LEARNING_ENABLED,
			'total_lessons' => count( $list ),
			'lessons' => $list,
		) );
	}

	public function rest_get_lesson_single( $request ) {
		$id = (int) $request->get_param( 'id' );
		$lessons = self::get_lessons_data();
		if ( ! isset( $lessons[ $id ] ) ) {
			return new WP_Error( 'not_found', 'Lesson not found', array( 'status' => 404 ) );
		}
		$lesson = $lessons[ $id ];
		// In public quiz query, return questions without disclosing correct answers
		$sanitized_quiz = array();
		foreach ( $lesson['quiz'] as $q ) {
			$sanitized_quiz[] = array(
				'id' => $q['id'],
				'question' => $q['question'],
				'options' => $q['options'],
			);
		}
		$lesson['quiz'] = $sanitized_quiz;
		return rest_ensure_response( array(
			'success' => true,
			'enabled' => IPOB_LEARNING_ENABLED,
			'lesson' => $lesson,
		) );
	}

	/**
	 * Evaluates submitted quiz answers, saves score, and marks lesson completion.
	 */
	public function rest_submit_quiz( $request ) {
		$user_id = get_current_user_id() ? get_current_user_id() : (int) $request->get_param( 'user_id' );
		$lesson_id = (int) $request->get_param( 'lesson_id' );
		$answers = (array) $request->get_param( 'answers' ); // format: array( 'q1_1' => 1, ... )

		$lessons = self::get_lessons_data();
		if ( ! isset( $lessons[ $lesson_id ] ) ) {
			return new WP_Error( 'not_found', 'Lesson does not exist', array( 'status' => 404 ) );
		}

		$lesson = $lessons[ $lesson_id ];
		$score = 0;
		$total = count( $lesson['quiz'] );
		$feedback = array();

		foreach ( $lesson['quiz'] as $q ) {
			$qid = $q['id'];
			$user_choice = isset( $answers[ $qid ] ) ? (int) $answers[ $qid ] : -1;
			$is_correct = ( $user_choice === $q['correct_index'] );
			if ( $is_correct ) {
				$score++;
			}
			$feedback[] = array(
				'id' => $qid,
				'is_correct' => $is_correct,
				'selected' => $user_choice,
				'correct_index' => $q['correct_index'],
				'explanation' => $q['explanation'],
			);
		}

		$passed = ( $score >= 3 ); // 60% passing mark
		$percentage = round( ( $score / $total ) * 100, 1 );

		// Save user progress in user meta
		$progress = get_user_meta( $user_id, 'ipob_learning_progress', true );
		if ( ! is_array( $progress ) ) {
			$progress = array();
		}

		$progress[ $lesson_id ] = array(
			'completed' => $passed,
			'score' => $score,
			'total' => $total,
			'percentage' => $percentage,
			'updated_at' => current_time( 'mysql' ),
		);
		update_user_meta( $user_id, 'ipob_learning_progress', $progress );

		return rest_ensure_response( array(
			'success' => true,
			'lesson_id' => $lesson_id,
			'score' => $score,
			'total' => $total,
			'percentage' => $percentage,
			'passed' => $passed,
			'feedback' => $feedback,
		) );
	}

	public function rest_get_progress( $request ) {
		$user_id = get_current_user_id() ? get_current_user_id() : (int) $request->get_param( 'user_id' );
		$progress = get_user_meta( $user_id, 'ipob_learning_progress', true );
		if ( ! is_array( $progress ) ) {
			$progress = array();
		}

		$completed_count = 0;
		foreach ( $progress as $p ) {
			if ( ! empty( $p['completed'] ) ) {
				$completed_count++;
			}
		}

		$total_lessons = 6;
		$overall_completion_pct = round( ( $completed_count / $total_lessons ) * 100, 1 );

		return rest_ensure_response( array(
			'success' => true,
			'user_id' => $user_id,
			'completed_lessons' => $completed_count,
			'total_lessons' => $total_lessons,
			'overall_completion_percentage' => $overall_completion_pct,
			'lesson_details' => $progress,
		) );
	}

	/**
	 * DPDP Act 2023: Export member learning data.
	 */
	public function rest_export_data( $request ) {
		$user_id = get_current_user_id() ? get_current_user_id() : (int) $request->get_param( 'user_id' );
		$user = get_userdata( $user_id );
		if ( ! $user ) {
			return new WP_Error( 'not_found', 'User not found', array( 'status' => 404 ) );
		}

		$progress = get_user_meta( $user_id, 'ipob_learning_progress', true );
		$consent = get_user_meta( $user_id, 'ipob_learning_consent_opt_in', true );

		$export_payload = array(
			'dpdp_export_timestamp' => current_time( 'c' ),
			'member_identifier' => $user->user_email,
			'dpdp_consent_status' => (bool) $consent,
			'learning_path_progress' => is_array( $progress ) ? $progress : array(),
			'legal_disclaimer' => 'Exported in compliance with Digital Personal Data Protection Act 2023.',
		);

		return rest_ensure_response( array(
			'success' => true,
			'export' => $export_payload,
		) );
	}

	/**
	 * DPDP Act 2023: Delete member learning data (Right to Erasure).
	 */
	public function rest_delete_data( $request ) {
		$user_id = get_current_user_id() ? get_current_user_id() : (int) $request->get_param( 'user_id' );
		if ( ! get_userdata( $user_id ) ) {
			return new WP_Error( 'not_found', 'User not found', array( 'status' => 404 ) );
		}

		delete_user_meta( $user_id, 'ipob_learning_progress' );
		delete_user_meta( $user_id, 'ipob_learning_consent_opt_in' );

		return rest_ensure_response( array(
			'success' => true,
			'message' => 'All member learning path data, quiz scores, and associated metadata have been permanently erased under DPDP regulations.',
			'deleted_at' => current_time( 'c' ),
		) );
	}

	/**
	 * Renders accessible HTML shortcode UI for the learning path.
	 */
	public function render_shortcode( $atts ) {
		if ( ! IPOB_LEARNING_ENABLED && ! ( defined( 'IPOB_TEST_MODE' ) && IPOB_TEST_MODE ) ) {
			return '<div class="ipob-learning-disabled" style="padding:16px;background:#f8fafc;border:1px solid #cbd5e1;border-radius:6px;color:#64748b;font-size:14px;"><strong>Notice:</strong> The IPO Bulletin Investor Learning Path is currently in offline preview and will launch soon.</div>';
		}

		$lessons = self::get_lessons_data();
		ob_start();
		?>
		<div class="ipob-learning-container" style="max-width:800px;margin:24px auto;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;">
			<div style="background:#0f172a;color:#ffffff;padding:24px;border-radius:8px 8px 0 0;">
				<div style="font-size:12px;color:#38bdf8;text-transform:uppercase;font-weight:700;">IPO Bulletin · Investor Education</div>
				<h2 style="margin:6px 0;font-size:22px;">Beginner IPO Investor Learning Path</h2>
				<p style="margin:0;font-size:14px;color:#94a3b8;">Master the primary market with 6 practical modules grounded in SEBI, NSE, and BSE statutory regulations.</p>
			</div>

			<div style="border:1px solid #e2e8f0;border-top:none;padding:20px;background:#ffffff;border-radius:0 0 8px 8px;">
				<?php foreach ( $lessons as $l ) : ?>
					<div style="border:1px solid #e2e8f0;border-radius:6px;padding:16px;margin-bottom:16px;background:#fafafa;">
						<div style="display:flex;justify-content:space-between;align-items:center;">
							<h3 style="margin:0;font-size:16px;color:#0f172a;">Lesson <?php echo esc_html( $l['id'] ); ?>: <?php echo esc_html( $l['title'] ); ?></h3>
							<span style="font-size:12px;background:#e2e8f0;color:#334155;padding:2px 8px;border-radius:12px;"><?php echo esc_html( $l['read_time_min'] ); ?> min read</span>
						</div>
						<p style="margin:8px 0;font-size:13px;color:#475569;"><?php echo esc_html( $l['summary'] ); ?></p>
						<div style="font-size:12px;color:#0369a1;margin-bottom:10px;">
							<strong>Official Source:</strong> <a href="<?php echo esc_url( $l['official_source']['url'] ); ?>" target="_blank" rel="noopener noreferrer" style="color:#0284c7;text-decoration:underline;"><?php echo esc_html( $l['official_source']['name'] ); ?></a> (<?php echo esc_html( $l['official_source']['note'] ); ?>)
						</div>
						<div style="font-size:12px;color:#64748b;">Includes 5-question interactive quiz.</div>
					</div>
				<?php endforeach; ?>

				<!-- DPDP Privacy and Consent Note -->
				<div style="margin-top:24px;padding:14px;background:#f8fafc;border:1px solid #cbd5e1;border-radius:6px;font-size:12px;color:#64748b;">
					<strong>DPDP Act 2023 Compliance:</strong> Progress and quiz scores are stored locally in your profile. You may download your learning transcript or request complete data deletion anytime from your member preferences page.
				</div>
			</div>
		</div>
		<?php
		return ob_get_clean();
	}
}

IPOB_Learning_Path::get_instance();
