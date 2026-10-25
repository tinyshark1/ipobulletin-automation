"""Apply Part 12: Reader sign-in modal logo replacement in ipob-accounts."""

def apply_part12():
    # 1. Update ipob-accounts.php
    php_path = "wp-plugin/ipob-accounts/ipob-accounts.php"
    with open(php_path, "r", encoding="utf-8") as f:
        php_src = f.read().replace("\r\n", "\n")

    # Version bump
    assert "Version: 1.0.4" in php_src, "Version 1.0.4 not found"
    php_src = php_src.replace("Version: 1.0.4", "Version: 1.0.5", 1)
    php_src = php_src.replace("define( 'IPOB_ACCOUNTS_VERSION', '1.0.4' );", "define( 'IPOB_ACCOUNTS_VERSION', '1.0.5' );", 1)

    # Add ipob_accounts_get_logo_url helper before enqueue
    helper_code = """/**
 * Resolve the IPO Bulletin logo URL for reader accounts UI.
 * Tries custom_logo theme mod, header image, then theme asset fallback.
 *
 * @return string Logo image URL.
 */
function ipob_accounts_get_logo_url() {
\t$custom_logo_id = function_exists( 'get_theme_mod' ) ? get_theme_mod( 'custom_logo' ) : 0;
\tif ( $custom_logo_id && function_exists( 'wp_get_attachment_image_src' ) ) {
\t\t$image = wp_get_attachment_image_src( $custom_logo_id, 'full' );
\t\tif ( ! empty( $image[0] ) ) {
\t\t\treturn $image[0];
\t\t}
\t}
\tif ( function_exists( 'get_header_image' ) && get_header_image() ) {
\t\treturn get_header_image();
\t}
\tif ( function_exists( 'get_template_directory_uri' ) ) {
\t\treturn get_template_directory_uri() . '/assets/logo-icon.webp';
\t}
\treturn function_exists( 'home_url' ) ? home_url( '/wp-content/themes/ipobulletin-v4/assets/logo-icon.webp' ) : '/wp-content/themes/ipobulletin-v4/assets/logo-icon.webp';
}

/**
 * Enqueue scripts and styles.
 */"""

    assert "/**\n * Enqueue scripts and styles.\n */" in php_src, "Enqueue comment not found"
    php_src = php_src.replace("/**\n * Enqueue scripts and styles.\n */", helper_code, 1)

    # Localize logoUrl
    old_localize = """\t// Localize AJAX and security nonces
\twp_localize_script( 'ipob-accounts-js', 'ipobAccountsSettings', array(
\t\t'ajaxUrl'        => admin_url( 'admin-ajax.php' ),
\t\t'restConfigUrl'  => rest_url( 'ipob-accounts/v1/config' ),
\t\t'nonce'          => wp_create_nonce( 'ipob_accounts_nonce' ),
\t\t'isLoggedIn'     => is_user_logged_in(),
\t\t'turnstileKey'   => $site_key,
\t) );"""

    new_localize = """\t// Localize AJAX, security nonces, and branding logo (N28 §12)
\twp_localize_script( 'ipob-accounts-js', 'ipobAccountsSettings', array(
\t\t'ajaxUrl'        => admin_url( 'admin-ajax.php' ),
\t\t'restConfigUrl'  => rest_url( 'ipob-accounts/v1/config' ),
\t\t'nonce'          => wp_create_nonce( 'ipob_accounts_nonce' ),
\t\t'isLoggedIn'     => is_user_logged_in(),
\t\t'turnstileKey'   => $site_key,
\t\t'logoUrl'        => ipob_accounts_get_logo_url(),
\t) );"""

    assert old_localize in php_src, "old_localize not found"
    php_src = php_src.replace(old_localize, new_localize, 1)

    # Modal logo replacement
    old_modal_header = """\t\t\t<!-- STEP 1: REQUEST OTP (EMAIL & CONSENT) -->
\t\t\t<div id="ipob-auth-step-1">
\t\t\t\t<div class="ipob-modal-header">
\t\t\t\t\t<div style="display:inline-flex; align-items:center; justify-content:center; width:36px; height:36px; border-radius:8px; background:var(--ipob-acc-teal); color:#FFF; font-weight:800; font-size:15px; margin-bottom:8px;">IB</div>
\t\t\t\t\t<h3 id="ipob-modal-title" class="ipob-modal-title">Reader Sign In / Sign Up</h3>"""

    new_modal_header = """\t\t\t<!-- STEP 1: REQUEST OTP (EMAIL & CONSENT) -->
\t\t\t<div id="ipob-auth-step-1">
\t\t\t\t<div class="ipob-modal-header">
\t\t\t\t\t<?php $logo_url = ipob_accounts_get_logo_url(); ?>
\t\t\t\t\t<img src="<?php echo esc_url( $logo_url ); ?>" alt="IPO Bulletin" class="ipob-auth-logo" width="44" height="44" loading="eager">
\t\t\t\t\t<h3 id="ipob-modal-title" class="ipob-modal-title">Reader Sign In / Sign Up</h3>"""

    assert old_modal_header in php_src, "old_modal_header not found"
    php_src = php_src.replace(old_modal_header, new_modal_header, 1)

    with open(php_path, "w", encoding="utf-8") as f:
        f.write(php_src)
    print("wp-plugin/ipob-accounts/ipob-accounts.php updated to 1.0.5 with logo support")

    # 2. Update accounts.css
    css_path = "wp-plugin/ipob-accounts/assets/css/accounts.css"
    with open(css_path, "r", encoding="utf-8") as f:
        css_src = f.read().replace("\r\n", "\n")

    logo_css = """\n/* N28 §12: Modal Brand Logo */
.ipob-auth-logo {
\tdisplay: inline-block;
\twidth: 44px;
\theight: 44px;
\tborder-radius: 8px;
\tobject-fit: contain;
\tmargin-bottom: 8px;
}
"""
    if ".ipob-auth-logo" not in css_src:
        css_src += logo_css
        with open(css_path, "w", encoding="utf-8") as f:
            f.write(css_src)
        print("wp-plugin/ipob-accounts/assets/css/accounts.css updated with .ipob-auth-logo")
    else:
        print(".ipob-auth-logo already in accounts.css")

if __name__ == "__main__":
    apply_part12()
