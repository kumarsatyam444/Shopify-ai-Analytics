# frozen_string_literal: true

class CreateQueryCaches < ActiveRecord::Migration[7.1]
  def change
    create_table :query_caches, id: :bigint do |t|
      # Foreign key
      t.references :shop, null: false, foreign_key: { on_delete: :cascade }

      # Query tracking
      t.string :query_hash, null: false, index: true
      t.jsonb :result, null: false
      t.datetime :expires_at

      t.timestamps
    end

    add_index :query_caches, [:shop_id, :query_hash], unique: true
  end
end
