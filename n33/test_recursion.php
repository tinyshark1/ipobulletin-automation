<?php
function link_terms_in_doc( $doc, $wrap, &$needles, &$terms, $max_links ) {
	$skip_tags = array( 'a', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'button', 'code', 'pre', 'th', 'script', 'style' );
	$xpath     = new DOMXPath( $doc );
	$all_text  = $xpath->query( './/text()', $wrap ) ?: array();

	$text_nodes = array();
	foreach ( $all_text as $node ) {
		$parent = $node->parentNode;
		$skip = false;
		while ( $parent && $parent instanceof DOMElement ) {
			if ( in_array( strtolower( $parent->nodeName ), $skip_tags, true ) ) {
				$skip = true;
				break;
			}
			$parent = $parent->parentNode;
		}
		if ( ! $skip ) {
			$text_nodes[] = $node;
		}
	}

	$used = array();
	$linked = array();
	$link_count = 0;

	// Term on own page
	$current_slug = '';
	if ( function_exists( 'is_singular' ) && is_singular( 'ipob_term' ) ) {
		$curr_post = function_exists( 'get_post' ) ? get_post() : null;
		if ( $curr_post && isset( $curr_post->post_name ) ) {
			$current_slug = $curr_post->post_name;
		}
	}
	if ( '' !== $current_slug ) {
		$used[ $current_slug ] = true;
	}

	$process_node = function( $node ) use ( &$process_node, $doc, &$needles, &$terms, &$used, &$linked, &$link_count, $max_links ) {
		if ( $link_count >= $max_links || ! $node || ! $node->parentNode ) {
			return;
		}
		$text = $node->nodeValue;
		if ( '' === trim( $text ) ) {
			return;
		}
		foreach ( $needles as $needle => $slug ) {
			if ( $link_count >= $max_links || '' === $needle || isset( $used[ $slug ] ) ) {
				continue;
			}
			$pattern = '/(?<![\w>])(' . preg_quote( $needle, '/' ) . ')(?![\w<])/i';
			$matches = array();
			if ( ! preg_match( $pattern, $text, $matches, PREG_OFFSET_CAPTURE ) ) {
				continue;
			}
			$t = $terms[ $slug ];
			$match = $matches[1];
			$before = substr( $text, 0, $match[1] );
			$matched_text = $match[0];
			$after = substr( $text, $match[1] + strlen( $matched_text ) );

			$frag = $doc->createDocumentFragment();
			if ( '' !== $before ) {
				$frag->appendChild( $doc->createTextNode( $before ) );
			}
			$link = $doc->createElement( 'a' );
			$link->setAttribute( 'class', 'ipob-term' );
			$link->setAttribute( 'href', esc_url_raw( $t['url'] ) );
			$link->setAttribute( 'data-term', esc_attr( $slug ) );
			$link->setAttribute( 'data-kind', esc_attr( $t['kind'] ) );
			$link->appendChild( $doc->createTextNode( $matched_text ) );
			$frag->appendChild( $link );

			$after_node = null;
			if ( '' !== $after ) {
				$after_node = $doc->createTextNode( $after );
				$frag->appendChild( $after_node );
			}

			$node->parentNode->replaceChild( $frag, $node );
			$used[ $slug ] = true;
			$linked[ $slug ] = true;
			$link_count++;

			if ( null !== $after_node && $link_count < $max_links ) {
				$process_node( $after_node );
			}
			break;
		}
	};

	foreach ( $text_nodes as $node ) {
		if ( $link_count >= $max_links ) {
			break;
		}
		$process_node( $node );
	}

	return array( 'linked' => $linked, 'count' => $link_count );
}
