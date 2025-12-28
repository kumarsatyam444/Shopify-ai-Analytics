# frozen_string_literal: true

class CreateShopifyTokens < ActiveRecord::Migration[7.1]
  def change
    create_table :shopify_tokens, id: :bigint do |t|
      # Foreign key
      t.references :shop, null: false, foreign_key: { on_delete: :cascade }

      # Token & scopes
      t.text :encrypted_token, null: false
      t.text :encrypted_token_iv
      t.text :encrypted_token_salt
      t.string :scopes

      # Expiration
      t.datetime :expires_at

      # Audit trail
      t.integer :usage_count, default: 0
      t.datetime :last_used_at

      t.timestamps
    end

    add_index :shopify_tokens, :shop_id, unique: true
  end
end
