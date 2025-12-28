# frozen_string_literal: true

module Api
  module V1
    class QuestionsController < ApplicationController
      before_action :authenticate_shop!
      before_action :validate_question_params, only: :create

      # POST /api/v1/questions
      def create
        start_time = Time.current

        # Retrieve shop and access token
        shop = Shop.find_by!(shop_domain: params[:store_id])
        access_token = shop.current_access_token

        # Mark token usage for audit
        shop.shopify_token.record_usage

        # Forward to Python AI service
        agent_service = PythonAgentService.new(
          shop.id,
          params[:question],
          access_token
        )

        result = agent_service.analyze

        # Cache result if successful
        cache_query(shop.id, params[:question], result)

        execution_time = ((Time.current - start_time) * 1000).to_i

        render json: {
          success: true,
          data: {
            answer: result[:answer],
            confidence: result[:confidence],
            metadata: result[:metadata].merge(total_time_ms: execution_time)
          }
        }, status: :ok
      rescue Shop::RecordNotFound
        render_error('Store not found', :not_found)
      rescue SecurityError => e
        Rails.logger.warn("Security error: #{e.message}")
        render_error('Authentication failed', :unauthorized)
      rescue AnalysisTimeoutError
        render_error('Analysis took too long. Please try again.', :gateway_timeout)
      rescue AnalysisError => e
        render_error(e.message, :bad_request)
      rescue StandardError => e
        Rails.logger.error("Unexpected error: #{e.class} - #{e.message}\n#{e.backtrace.first(5).join("\n")}")
        render_error('Internal server error', :internal_server_error)
      end

      private

      def authenticate_shop!
        store_id = params[:store_id]
        raise ArgumentError, "store_id required" if store_id.blank?

        shop = Shop.find_by(shop_domain: store_id)
        raise Shop::RecordNotFound, "Store not found: #{store_id}" unless shop
        raise SecurityError, "Store is not active" unless shop.active?
        raise SecurityError, "OAuth not complete for store" unless shop.oauth_complete?

        @current_shop = shop
      end

      def validate_question_params
        raise ArgumentError, "question required" if params[:question].blank?
        raise ArgumentError, "question too short (min 3 chars)" if params[:question].length < 3
        raise ArgumentError, "question too long (max 500 chars)" if params[:question].length > 500
      end

      def cache_query(shop_id, question, result)
        query_hash = Digest::SHA256.hexdigest(question)
        QueryCache.cache_result(shop_id, query_hash, result)
      rescue => e
        Rails.logger.warn("Failed to cache query: #{e.message}")
        # Non-critical, don't fail the request
      end

      def render_error(message, status)
        render json: {
          success: false,
          error: {
            message: message,
            timestamp: Time.current.iso8601
          }
        }, status: status
      end
    end
  end
end
