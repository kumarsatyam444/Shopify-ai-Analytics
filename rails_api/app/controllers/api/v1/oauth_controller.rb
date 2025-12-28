# frozen_string_literal: true

module Api
  module V1
    class OAuthController < ApplicationController
      # GET /api/v1/oauth/authorize
      # Redirect user to Shopify OAuth
      def authorize
        shop_domain = params[:shop]&.downcase&.strip
        raise ArgumentError, "shop parameter required" if shop_domain.blank?

        callback_url = oauth_callback_url

        oauth_service = ShopifyOAuthService.new(shop_domain)
        auth_url = oauth_service.authorization_url(callback_url)

        # Store state for CSRF protection
        session[:oauth_state] = SecureRandom.hex(32)

        redirect_to auth_url, allow_other_host: true
      rescue ArgumentError => e
        render_error(e.message, :bad_request)
      rescue ShopifyOAuthError => e
        render_error("OAuth initialization failed: #{e.message}", :bad_request)
      end

      # GET /api/v1/oauth/callback
      # Handle Shopify OAuth callback
      def callback
        code = params[:code]
        shop_domain = params[:shop]&.downcase&.strip
        state = params[:state]

        # Validate CSRF state
        raise SecurityError, "Invalid state parameter" if state.blank? || state != session[:oauth_state]
        raise ArgumentError, "Missing code parameter" if code.blank?
        raise ArgumentError, "Missing shop parameter" if shop_domain.blank?

        # Exchange code for token
        oauth_service = ShopifyOAuthService.new(shop_domain)
        access_token = oauth_service.exchange_code_for_token(code)

        # Store token securely
        shop = oauth_service.store_token(access_token)

        # Clear session
        session.delete(:oauth_state)

        render json: {
          success: true,
          message: "Store connected successfully",
          data: {
            shop_domain: shop.shop_domain,
            shop_id: shop.id
          }
        }, status: :ok
      rescue SecurityError => e
        Rails.logger.warn("OAuth security error: #{e.message}")
        render_error("Authorization failed: #{e.message}", :unauthorized)
      rescue ArgumentError => e
        render_error(e.message, :bad_request)
      rescue ShopifyOAuthError => e
        render_error("Token exchange failed: #{e.message}", :bad_request)
      rescue ShopifyRateLimitError
        render_error("Shopify API rate limit exceeded. Please try again later.", :too_many_requests)
      rescue StandardError => e
        Rails.logger.error("Unexpected OAuth error: #{e.class} - #{e.message}")
        render_error("Internal server error", :internal_server_error)
      end

      private

      def render_error(message, status)
        render json: {
          success: false,
          error: {
            message: message,
            timestamp: Time.current.iso8601
          }
        }, status: status
      end

      def oauth_callback_url
        api_v1_oauth_callback_url(host: ENV.fetch('CALLBACK_HOST', 'localhost:3000'))
      end
    end
  end
end
