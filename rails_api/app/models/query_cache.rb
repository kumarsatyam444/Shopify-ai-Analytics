# frozen_string_literal: true

class QueryCache < ApplicationRecord
  belongs_to :shop

  validates :query_hash, presence: true
  validates :result, presence: true, json: true
  validates :shop_id, presence: true

  CACHE_TTL = 24.hours.freeze

  scope :valid, -> { where("created_at > ?", CACHE_TTL.ago) }
  scope :by_query_hash, ->(hash) { where(query_hash: hash) }

  # Find cached result if exists and not expired
  def self.find_cached(shop_id, query_hash)
    valid
      .by_query_hash(query_hash)
      .where(shop_id: shop_id)
      .first
  end

  # Create cache entry
  def self.cache_result(shop_id, query_hash, result)
    create!(
      shop_id: shop_id,
      query_hash: query_hash,
      result: result,
      expires_at: Time.current + CACHE_TTL
    )
  end

  # Cleanup expired entries
  def self.cleanup_expired
    where("expires_at < ?", Time.current).delete_all
  end
end
