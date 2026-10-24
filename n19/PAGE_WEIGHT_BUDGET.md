# C3: Page Weight Budget

Each page type has a maximum HTML payload budget. Exceeding triggers image lazy-load
and JS deferral.

| Page type         | HTML budget | Image budget | Total budget | Lazy-load | JS defer |
|-------------------|-------------|--------------|--------------|-----------|----------|
| IPO hub (`/ipo/*`)  | 150 KB      | 300 KB       | 500 KB       | yes       | yes      |
| Stock hub (`/stocks/*`) | 120 KB   | 200 KB       | 400 KB       | yes       | yes      |
| Index hub (`/index/*`)  | 100 KB   | 150 KB       | 300 KB       | yes       | yes      |
| Guide (`/guides/*`)     | 120 KB   | 200 KB       | 400 KB       | yes       | yes      |
| News (`/news/*`)        | 80 KB    | 150 KB       | 250 KB       | yes       | yes      |
| Glossary (`/glossary/*`) | 80 KB  | 50 KB        | 150 KB       | yes       | yes      |
| Homepage               | 150 KB   | 300 KB       | 500 KB       | yes       | yes      |
| Archive/Search         | 100 KB   | 200 KB       | 400 KB       | yes       | yes      |

## Enforcement (WordPress theme)

```php
function ipob_check_page_weight() {
    if ( ! is_singular() ) return;
    $budget = ipob_page_weight_budget( get_queried_object_id() );
    if ( $budget['over'] ) {
        // Add lazy-load + defer attrs
        add_filter( 'wp_lazy_loading_enabled', '__return_true' );
        add_filter( 'script_loader_tag', function( $tag ) {
            return str_replace( ' src', ' defer src', $tag );
        } );
    }
}
add_action( 'wp_enqueue_scripts', 'ipob_check_page_weight' );
```

## Thresholds

- HTML over budget: > 80% → add lazy-load to images inside the_content
- Total over budget: > 90% → defer non-critical JS
- Critical path CSS only up to budget; remainder loaded async
