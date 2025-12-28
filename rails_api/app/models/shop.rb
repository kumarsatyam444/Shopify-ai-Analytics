# frozen_string_literal: true

class Shop < ApplicationRecord
  has_one :shopify_token, dependent: :destroy
  has_many :query_caches, dependent: :destroy

  validates :shop_domain, presence: true, uniqueness: true
  validates :api_key, presence: true
  validates :api_secret, presence: true

  scope :active, -> { where(active: true) }

  # Safely retrieve current access token
  def current_access_token
    token = shopify_token&.token
    raise SecurityError, "No valid token for shop: #{shop_domain}" unless token

    token
  end

  # Check if OAuth is complete
  def oauth_complete?
    shopify_token&.persisted? && shopify_token&.token.present?
  end

  # Revoke all tokens (logout)
  def revoke_tokens!
    shopify_token&.destroy
    update!(active: false)
  end

  # Clean up old cache entries
  def cleanup_cache
    query_caches.where("created_at < ?", 24.hours.ago).delete_all
  end
end
