# frozen_string_literal: true

class PythonAgentService
  PYTHON_SERVICE_URL = ENV.fetch('PYTHON_SERVICE_URL', 'http://localhost:8000')
  REQUEST_TIMEOUT = 60.seconds

  def initialize(shop_id, question, access_token)
    @shop_id = shop_id
    @question = question
    @access_token = access_token
  end

  # Send question to Python agent and get structured response
  def analyze
    validate_inputs!

    response = execute_request

    parse_response(response)
  rescue Timeout::Error
    raise AnalysisTimeoutError, "Python agent request timed out after #{REQUEST_TIMEOUT}s"
  rescue StandardError => e
    Rails.logger.error("Python agent error: #{e.class} - #{e.message}")
    raise AnalysisError, "Failed to analyze question: #{e.message}"
  end

  private

  def validate_inputs!
    raise ArgumentError, "shop_id required" if @shop_id.blank?
    raise ArgumentError, "question required" if @question.blank?
    raise ArgumentError, "access_token required" if @access_token.blank?
  end

  def execute_request
    uri = URI("#{PYTHON_SERVICE_URL}/analyze")

    payload = {
      store_id: @shop_id,
      question: @question,
      shopify_token: @access_token
    }

    http = Net::HTTP.new(uri.host, uri.port)
    http.read_timeout = REQUEST_TIMEOUT.to_i
    http.open_timeout = 10

    request = Net::HTTP::Post.new(uri)
    request['Content-Type'] = 'application/json'
    request['Authorization'] = "Bearer #{ENV.fetch('PYTHON_SERVICE_SECRET')}"
    request.body = payload.to_json

    response = http.request(request)

    raise HTTPError, "HTTP #{response.code}: #{response.body}" unless response.is_a?(Net::HTTPSuccess)

    response
  end

  def parse_response(response)
    body = JSON.parse(response.body)

    {
      answer: body['answer'],
      confidence: body['confidence'],
      data: body['data'],
      metadata: {
        reasoning: body['reasoning'],
        query: body['query'],
        execution_time_ms: body['execution_time_ms']
      }
    }
  rescue JSON::ParserError => e
    raise AnalysisError, "Invalid response from Python service: #{e.message}"
  end
end
