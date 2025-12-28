# frozen_string_literal: true

class ShopifyOAuthService
  SCOPES = %w[
    read:orders
    read:products
    read:inventory
    read:customers
    read:analytics
  ].freeze

  def initialize(shop_domain, api_key = ENV['SHOPIFY_API_KEY'])
    @shop_domain = sanitize_domain(shop_domain)
    @api_key = api_key
    @api_secret = ENV.fetch('SHOPIFY_API_SECRET')
  end

  # Step 1: Generate authorization URL
  def authorization_url(callback_url)
    raise ArgumentError, "Invalid shop domain" unless valid_domain?

    query_params = {
      client_id: @api_key,
      scope: SCOPES.join(','),
      redirect_uri: callback_url,
      state: generate_nonce
    }

    "https://#{@shop_domain}/admin/oauth/authorize?#{query_params.to_query}"
  end

  # Step 2: Exchange auth code for access token
  def exchange_code_for_token(code)
    raise ArgumentError, "Invalid code provided" if code.blank?

    response = HTTParty.post(
      "https://#{@shop_domain}/admin/oauth/access_token",
      body: {
        client_id: @api_key,
        client_secret: @api_secret,
        code: code
      }
    )

    handle_token_response(response)
  end

  # Step 3: Store token securely
  def store_token(access_token, scope = SCOPES.join(','))
    shop = find_or_create_shop(@shop_domain)

    ShopifyToken.find_or_create_by!(shop_id: shop.id) do |token|
      token.token = access_token
      token.scopes = scope
      token.expires_at = 1.year.from_now
    end

    shop.update!(active: true, oauth_complete_at: Time.current)
    shop
  end

  private

  def sanitize_domain(domain)
    domain.downcase.strip.sub(/^https?:\/\//, '').sub(/\/$/, '')
  end

  def valid_domain?
    @shop_domain =~ /^[a-z0-9-]+\.myshopify\.com$/i
  end

  def handle_token_response(response)
    case response.code
    when 200
      response.parsed_response['access_token']
    when 401
      raise ShopifyOAuthError, "Invalid credentials: #{response.parsed_response['error_description']}"
    when 429
      raise ShopifyRateLimitError, "Too many requests"
    else
      raise ShopifyOAuthError, "OAuth failed: HTTP #{response.code}"
    end
  end

  def find_or_create_shop(domain)
    Shop.find_or_create_by!(shop_domain: domain) do |shop|
      shop.api_key = @api_key
      shop.api_secret = @api_secret
    end
  end

  def generate_nonce
    SecureRandom.hex(32)
  end
end
