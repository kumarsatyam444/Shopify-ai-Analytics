# frozen_string_literal: true

class ShopifyToken < ApplicationRecord
  belongs_to :shop

  validates :token, presence: true, encrypted: true
  validates :shop_id, presence: true, uniqueness: true

  # Encrypt sensitive token before storing
  attr_encrypted :token,
    key: ENV.fetch('ENCRYPTION_KEY'),
    algorithm: 'aes-256-gcm',
    mode: :per_attribute_iv_and_salt,
    allow_empty_string: false

  # Check if token is expired
  def expired?
    expires_at.present? && expires_at < Time.current
  end

  # Refresh token if needed
  def refresh_if_needed!
    return unless expired?
    raise TokenExpiredError, "Token expired for shop: #{shop.shop_domain}"
  end

  # Mark token as used (for audit trail)
  def record_usage
    update!(last_used_at: Time.current, usage_count: usage_count + 1)
  end
end
