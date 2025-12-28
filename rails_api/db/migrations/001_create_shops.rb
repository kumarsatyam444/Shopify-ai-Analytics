# frozen_string_literal: true

class CreateShops < ActiveRecord::Migration[7.1]
  def change
    create_table :shops, id: :bigint do |t|
      # Shopify identifiers
      t.string :shop_domain, null: false, index: { unique: true }
      t.string :api_key, null: false
      t.string :api_secret, null: false

      # OAuth state
      t.boolean :active, default: true
      t.datetime :oauth_complete_at

      # Metadata
      t.jsonb :metadata, default: {}

      t.timestamps
    end
  end
end
